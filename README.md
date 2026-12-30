# .github

Shared defaults for every repository under `nathanzm`:

- **Security policy** (`SECURITY.md`) and a **contributing notice** (`CONTRIBUTING.md`: these repos aren't intended for outside contributions), shown on every repo that has none of its own.
- **One reusable CI workflow, `standards.yml`**, that every repo calls. It detects the languages in the repo and runs each one's gate:

| Job | Runs | Checks |
|---|---|---|
| `detect` | Always | Finds the languages; fails on code in a language with no gate here |
| `secrets` | Always | gitleaks over the full history of the checked-out commit |
| `vendor-files` | Always | No AI-vendor-specific files |
| `dependency-review` | PRs to public repos | Vulnerable dependencies added by the PR |
| `actionlint` | Workflows present | actionlint (with shellcheck) over every workflow |
| `perl` | Perl present | perltidy, Perl::Critic, tests with a 100% statement and branch coverage floor |
| `python` | Python present | ruff format and lint, mypy strict, pytest with a 100% line and branch coverage floor, using the shared dev tools in `python/` |
| `result` | Always | The one required check: every gate that should run passed, and the rest were skipped |

## Use

Call it from `.github/workflows/ci.yml` at `@main`, and require only `standards / result` on `main`:

```yaml
jobs:
  standards:
    uses: nathanzm/.github/.github/workflows/standards.yml@main
    # with:
    #   exclude: vendor/ third_party/   # path prefixes detection ignores
```

The repo template includes this file. Adding a language turns on its gate with no change to the caller or its required check. Code in a language with no gate fails `detect` until a gate is added here. Changes here reach every caller as soon as they merge, so this repo is the one place where third-party actions and tools are pinned; callers pin nothing.

## Build and release

Two optional workflows for a repo that ships files, such as an installer:

- **`build.yml`** runs the repo's own build command on the runner it names, and fails when the command fails or makes no file. The files can be downloaded from the run. Called from `ci.yml`, its check `<job> / build` can be required on `main`.
- **`release.yml`** turns a version tag into a draft release with those files. It refuses a tag that isn't on the default branch or that differs from `v<version>`. A person checks the draft and publishes it.

The build command tells the version by writing `version=<version>` to `$GITHUB_OUTPUT`. A release is its own workflow in the repo, `.github/workflows/release.yml`:

```yaml
name: release

on:
  push:
    tags: ["v*"]

permissions:
  contents: read

jobs:
  build:
    uses: nathanzm/.github/.github/workflows/build.yml@main
    with:
      runs-on: windows-2025       # default: ubuntu-24.04
      run: tools\package.bat      # the repo's own script
      files: dist/*.exe
      # timeout-minutes: 60
  release:
    needs: build
    permissions:
      contents: write             # creates the draft
    uses: nathanzm/.github/.github/workflows/release.yml@main
    with:
      version: ${{ needs.build.outputs.version }}
```

## Perl setup

The `perl` gate runs in the repo root and expects these files there:

- `t/`: the tests, run with `prove`.
- `packages-apt.txt` (optional): Ubuntu packages the code needs, one per line. GitHub reads any `requirements*.txt` as a list of Python packages, so these lists have another name.
- `packages-cpan.txt` (optional): CPAN packages Ubuntu doesn't have, in install order, one per line as `<sha256>  <path under authors/id/>`. Every dependency has to be listed: CI downloads nothing else. Take each hash from the `CHECKSUMS` file in the package's CPAN folder.

Exclude a line or branch from coverage only with Devel::Cover's inline `# uncoverable` comment and a reason. Put code that branches in named subs: the coverage tool can't see branches in anonymous subs at a module's top level. A file that keeps its own layout starts with perltidy's `#<<<` marker and a reason.

## Python setup

The `python` gate runs in the repo root and expects these files there.

`pyproject.toml` (rename `example`; code in `src/<package>/`, tests in `tests/`):

```toml
[project]
name = "example"
version = "0.1.0"
description = "TODO: one-line description."
requires-python = ">=3.14"

[tool.ruff]
target-version = "py314"

[tool.ruff.lint]
# pycodestyle, pyflakes, isort, bugbear, pyupgrade, bandit security rules,
# comprehensions, simplify, ruff-specific.
select = ["E", "W", "F", "I", "B", "UP", "S", "C4", "SIM", "RUF"]

[tool.ruff.lint.per-file-ignores]
# pytest uses plain assert.
"tests/**" = ["S101"]

[tool.mypy]
strict = true
files = ["src", "tests"]
mypy_path = "src"

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
addopts = "--strict-markers"
markers = ["integration: uses real external dependencies (files, processes, services)"]

[tool.coverage.run]
source = ["src"]
branch = true
```

Dev tools are shared: `python/requirements-dev.txt` here pins ruff, mypy, pytest, pytest-cov and Hypothesis, with every package (the tools' own dependencies included) pinned and hashed. The gate installs it in one go with the repo's own files when they exist:

- `requirements.txt`: the repo's runtime packages.
- `requirements-dev.txt`: only the repo's extra dev packages (for example a library its tests need), never the shared tools.

A dev tool that another repo uses, or likely will, goes in the shared set here, not in a repo's extras; a tool in one repo's extras moves here as soon as a second repo needs it.

Each is generated with hashes from a `.in` file listing exact pins, and committed; CI refuses to install anything unpinned or unhashed, and a version that clashes with the shared file fails the install. Generate after any change to a `.in` file:

```sh
pip install pip-tools
pip-compile --generate-hashes --strip-extras requirements-dev.in
```

A repo with either file adds `.github/dependabot.yml` (other ecosystems, such as `github-actions`, join the same group the same way, so every version update arrives in one pull request):

```yaml
version: 2
multi-ecosystem-groups:
  dependencies:
    schedule:
      interval: weekly
updates:
  - package-ecosystem: pip
    directory: /
    multi-ecosystem-group: dependencies
    patterns: ["*"]
    # Also the dependencies' own dependencies pinned in the .txt files.
    allow:
      - dependency-type: all
    cooldown:
      default-days: 7
```

The shared tools are bumped here, once, by this repo's Dependabot. Callers always get them from `main`. This repo's own CI runs the python gate on `selftest/` (a minimal package configured by the root `pyproject.toml`) with the tools from the commit under test, so every change to them, Dependabot's included, is checked before it merges.

`.gitignore` additions: `__pycache__/`, `*.py[cod]`, `.venv/`, `build/`, `dist/`, `*.egg-info/`, `.coverage`, `.coverage.*`, `htmlcov/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`.

Local checks, as CI runs them:

```sh
python3 -m venv .venv && . .venv/bin/activate
curl -fsSLo .venv/shared-requirements-dev.txt https://raw.githubusercontent.com/nathanzm/.github/main/python/requirements-dev.txt  # may lag a just-merged bump by a few minutes
pip install --require-hashes --only-binary :all: -r .venv/shared-requirements-dev.txt  # plus -r for each of the repo's own files
ruff format && ruff check && mypy
pytest --cov --cov-branch --cov-report=term-missing --cov-fail-under=100
```

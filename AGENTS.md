# AGENTS.md

Guidance for anyone, human or AI, working in this repository.

## What this repo is
Default community health files and the reusable GitHub Actions workflows for every repo owned by `nathanzm`: `standards.yml` (the checks every repo runs), and `build.yml` and `release.yml` (for repos that ship files). Other repos run this code in their CI, so a change here changes every caller's required checks. Treat it as security-critical.

## Rules
- **Security first.** Every workflow declares `permissions: contents: read` at the top and widens per job only when a job truly needs it. Checkout always uses `persist-credentials: false`.
- **Pin everything.** Third-party actions are pinned by full commit SHA, with the version in a trailing comment. Downloaded binaries are pinned by version and verified against a SHA-256 written in the workflow, never against a checksum file fetched at run time from the tool's publisher. The one hash file read at run time is this repo's own `python/requirements-dev.txt` (the shared Python dev tools, every package pinned and hashed), checked out from this repo's `main` (or, in this repo's own CI, read from the commit under test): it changes only through a reviewed PR here, the same trust as the workflow itself.
- **No secrets, no `pull_request_target`.** Reusable workflows take no secrets.
- **Coverage floors live here.** The 100% floor is set on the command line in each gate of `standards.yml` so a calling repo can't lower it.
- **Fail closed.** `detect` fails on code in a language with no gate, and `result` passes only when every gate that should run succeeded. A new gate gets an extension list in `detect`, a job with `if:` on its output, and a line in `result`.
- **General only.** This repo holds what any repo could use, and names no repo that uses it. What only one repo needs stays there; callers pass in what differs.
- **Vendor-neutral.** No AI-vendor-specific files (`CLAUDE.md`, `.claude/`, `GEMINI.md`, `.cursor/`, `.github/copilot-instructions.md`, and so on). This file is the only AI guidance.
- File names: workflows and config files are `snake_case`. Text files use LF line endings (`.gitattributes`).
- Keep docs short and in the present tense; no history narration.

## Changing a workflow
Callers use these workflows at `@main`, so a merged change reaches every repo at once. Test before merging:
1. Run `actionlint` locally if it's available; CI runs it either way.
2. This repo's CI runs the PR's own `standards.yml` (`uses: ./`), including the python gate on `selftest/`. For anything that depends on the caller (another repo's files, a failing case), point a scratch repo's caller at the pull request's branch (`@<branch>`; it still takes the shared Python tools from `main`), and check one run that must pass and one that must fail (for example 99% coverage, or a fake secret). Point it back at `@main` after merging.
3. Keep the `result` job's name stable: it's every caller's only required check (`standards / result`), so renaming it breaks every caller's ruleset.

## Bumping pinned tools
- Actions: Dependabot opens the PRs (7-day cooldown).
- Shared Python dev tools (`python/requirements-dev.in`, hashed into `.txt` with `pip-compile --generate-hashes --strip-extras`): Dependabot opens the PRs in the same weekly group. A change reaches every Python caller at once; this repo's CI checks it first by running the python gate on `selftest/` with the tools from the PR's commit.
- gitleaks and actionlint: update the version and the SHA-256 together, taking the checksum from the release's official checksums file.

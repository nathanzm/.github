"""Tests for the self-test package: one hand-picked case and one property."""

from hypothesis import given
from hypothesis import strategies as st

from selftest import clamp


def test_clamp_below_range() -> None:
    """
    test_clamp_below_range

    A value under the range becomes the lower bound.
    """
    assert clamp(-5, 0, 10) == 0


@given(st.integers(), st.integers(), st.integers())
def test_clamp_stays_in_range(value: int, low: int, span: int) -> None:
    """
    test_clamp_stays_in_range

    For any range, the result lies inside it (exercises Hypothesis, one of the
    shared tools).

    Args:
        value (int): Any value.
        low (int): The range's lower bound.
        span (int): Its width, taken as non-negative.
    """
    high = low + abs(span)
    assert low <= clamp(value, low, high) <= high

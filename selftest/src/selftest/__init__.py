"""Minimal package the self-test runs the python gate on."""


def clamp(value: int, low: int, high: int) -> int:
    """
    clamp

    Limits a value to a closed range.

    Args:
        value (int): The value to limit.
        low (int): The smallest allowed value.
        high (int): The largest allowed value; at least low.

    Returns:
        int: value, or the nearer bound when it lies outside the range.
    """
    if value < low:
        return low
    return min(value, high)

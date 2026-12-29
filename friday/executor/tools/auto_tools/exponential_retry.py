"""Auto-generated exponential retry calculation utility."""

from __future__ import annotations

from smolagents import tool


@tool
def next_retry_delay_seconds(current_delay: float, multiplier: float = 2.0, max_delay: float = 60.0) -> float:
    """
    Return the next exponential backoff delay in seconds, bounded by max_delay.

    Args:
        current_delay: Previous delay duration in seconds.
        multiplier: Growth factor for the next delay.
        max_delay: Maximum delay allowed in seconds.

    Returns:
        Next bounded delay in seconds.
    """
    next_val = max(0.1, float(current_delay)) * max(1.0, float(multiplier))
    return min(float(max_delay), next_val)

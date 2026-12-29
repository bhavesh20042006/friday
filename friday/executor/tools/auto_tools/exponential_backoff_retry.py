"""Auto-generated exponential backoff helper utility."""

from __future__ import annotations

import time
from smolagents import tool


@tool
def compute_exponential_backoff_delay(
    attempt: int,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    max_delay: float = 60.0,
) -> float:
    """
    Compute the bounded exponential backoff wait duration in seconds for a retry attempt.

    Args:
        attempt: Zero-based retry attempt index.
        initial_delay: Base delay in seconds for attempt 0.
        backoff_factor: Exponential multiplier per retry attempt.
        max_delay: Maximum cap on returned delay in seconds.

    Returns:
        Delay duration in seconds, capped at max_delay.
    """
    delay = max(0.0, float(initial_delay)) * (max(1.0, float(backoff_factor)) ** max(0, int(attempt)))
    return min(float(max_delay), delay)


def exponential_backoff_retry(func, *args, max_retries: int = 5, initial_delay: float = 1.0, backoff_factor: float = 2.0, **kwargs):
    """Execute a callable synchronously with bounded exponential backoff retries."""
    delay = initial_delay
    for i in range(max_retries + 1):
        try:
            return func(*args, **kwargs)
        except Exception:
            if i < max_retries:
                time.sleep(delay)
                delay *= backoff_factor
            else:
                raise

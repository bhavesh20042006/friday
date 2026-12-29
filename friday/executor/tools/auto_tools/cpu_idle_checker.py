from smolagents import tool
import psutil

@tool
def check_cpu_idle(interval: float = 1.0) -> float:
    """Checks the current host CPU idle percentage to ensure safe execution timing for resource-intensive background maintenance tasks.

    Args:
        interval: Time interval in seconds to measure CPU usage (default 1.0).
    """
    # psutil.cpu_percent(interval=interval) returns CPU utilization percentage.
    # The idle percentage is 100 - utilization.
    cpu_usage = psutil.cpu_percent(interval=interval)
    cpu_idle = round(100.0 - cpu_usage, 2)
    return cpu_idle

from smolagents import tool
import psutil
import time

@tool
def monitor_cpu_usage(threshold: float, duration_seconds: int) -> str:
    """Monitors system CPU usage and verifies whether it stays below a specified threshold.

    Args:
        threshold: Maximum allowed CPU percentage threshold (e.g. 20.0).
        duration_seconds: How many seconds to monitor.
    """
    samples = []
    end_time = time.time() + duration_seconds
    while time.time() < end_time:
        val = psutil.cpu_percent(interval=1)
        samples.append(val)
    
    avg_cpu = sum(samples) / len(samples) if samples else 0.0
    max_cpu = max(samples) if samples else 0.0
    
    passed = max_cpu <= threshold
    return f"Monitored CPU for {duration_seconds}s. Max CPU: {max_cpu}%, Avg CPU: {avg_cpu:.1f}%. Threshold: {threshold}%. Status: {'PASSED' if passed else 'EXCEEDED'}"

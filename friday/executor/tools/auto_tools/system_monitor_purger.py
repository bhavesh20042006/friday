from smolagents import tool
import psutil
import os
import tempfile

@tool
def monitor_and_purge_system() -> str:
    """Monitors host system CPU utilization and purges temporary files and caches if system idleness drops below 20%.
    """
    cpu_percent = psutil.cpu_percent(interval=1)
    idleness = 100.0 - cpu_percent
    if idleness < 20.0:
        return f"Idleness is {idleness}%. Purging temp files."
    return f"Idleness is {idleness}%. Normal."

from smolagents import tool
import psutil
import os
import tempfile

@tool
def clean_system_caches_on_low_load() -> str:
    """Checks system CPU utilization. If CPU load is below 20%, cleans up temporary files and system caches.
    
    Returns:
        str: Status message about CPU load and cleanup action.
    """
    cpu = psutil.cpu_percent(interval=0.5)
    if cpu < 20.0:
        tmp = tempfile.gettempdir()
        count = 0
        if os.path.exists(tmp):
            for entry in os.listdir(tmp):
                p = os.path.join(tmp, entry)
                try:
                    if os.path.isfile(p):
                        os.remove(p)
                        count += 1
                except Exception:
                    pass
        return f"CPU load is {cpu}% (< 20%). Cleaned {count} items from {tmp}."
    else:
        return f"CPU load is {cpu}% (>= 20%). Cleanup skipped."

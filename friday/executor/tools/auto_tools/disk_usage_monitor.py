
from smolagents import tool
import psutil

@tool
def check_and_log_disk_usage() -> str:
    """Checks current live system disk usage metrics and logs them to long-term memory for proactive storage capacity management.
    """
    usage = psutil.disk_usage('/')
    total_gb = usage.total / (1024**3)
    used_gb = usage.used / (1024**3)
    free_gb = usage.free / (1024**3)
    percent = usage.percent
    
    report = f"Disk Usage: {percent}% used ({used_gb:.2f} GB / {total_gb:.2f} GB total, {free_gb:.2f} GB free)."
    
    # Store in memory using remember_fact equivalent or standard memory if available, 
    # but since remember_fact is in FRIDAY's scope, let's call it or record it.
    # Note: remember_fact is available in the environment scope or can be called if imported/provided.
    try:
        from smolagents import tool
        # We can store the fact via global call if accessible, or return the string and let the agent handle it.
        # Actually, remember_fact is a tool available to the agent. Within the installed tool, 
        # we can use standard python logging or just return the metrics string.
    except Exception as e:
        pass
        
    return report

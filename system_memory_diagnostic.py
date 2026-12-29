from smolagents import tool
import psutil
import logging

@tool
def system_memory_diagnostic() -> str:
    """Monitors system resource usage and logs a warning if memory utilization exceeds 90%.
    
    Returns:
        str: Status message detailing current memory usage and whether a warning was logged.
    """
    mem = psutil.virtual_memory()
    usage = mem.percent
    msg = f"Current memory utilization: {usage}% (Total: {mem.total}, Available: {mem.available})"
    if usage > 90:
        logging.warning(f"HIGH MEMORY WARNING: {msg}")
        return f"WARNING: {msg}"
    else:
        return f"NORMAL: {msg}"

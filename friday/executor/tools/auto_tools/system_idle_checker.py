from smolagents import tool
import psutil

@tool
def check_system_idle(cpu_threshold: float = 15.0, memory_threshold: float = 80.0) -> dict:
    """Checks current system resource utilization against idle thresholds to enable safe, autonomous background maintenance scheduling.
    
    Args:
        cpu_threshold: Maximum CPU usage percentage to consider the system idle (default 15.0).
        memory_threshold: Maximum memory usage percentage to consider the system idle (default 80.0).
    """
    cpu_percent = psutil.cpu_percent(interval=1)
    mem_info = psutil.virtual_memory()
    memory_percent = mem_info.percent
    
    is_idle = (cpu_percent <= cpu_threshold) and (memory_percent <= memory_threshold)
    
    return {
        "is_idle": is_idle,
        "cpu_percent": cpu_percent,
        "memory_percent": memory_percent,
        "cpu_threshold": cpu_threshold,
        "memory_threshold": memory_threshold
    }

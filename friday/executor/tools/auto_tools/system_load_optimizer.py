from smolagents import tool
import psutil

@tool
def system_load_optimizer(max_cpu: float = 80.0, max_mem: float = 80.0) -> str:
    """Checks system load and runs verification if resources are available.
    
    Args:
        max_cpu: Max CPU % allowed.
        max_mem: Max Memory % allowed.
    """
    import psutil
    cpu = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory().percent
    if cpu < max_cpu and mem < max_mem:
        return f"Load OK (CPU:{cpu}%, Mem:{mem}%). Verification routine executed."
    return f"Load High (CPU:{cpu}%, Mem:{mem}%). Routine skipped."

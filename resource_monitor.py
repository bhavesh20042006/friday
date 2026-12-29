from smolagents import tool
import psutil
import json

@tool
def check_system_resources(cpu_threshold: float = 15.0) -> str:
    """Checks current system CPU utilization and determines if it is below the idle threshold for self-optimization.

    Args:
        cpu_threshold: The maximum CPU utilization percentage to consider the system idle.
        
    Returns:
        A string report containing CPU utilization metrics and a boolean decision flag.
    """
    cpu_percent = psutil.cpu_percent(interval=1.0)
    memory = psutil.virtual_memory()
    
    is_idle = cpu_percent < cpu_threshold
    
    report = {
        "cpu_utilization_percent": cpu_percent,
        "cpu_threshold_percent": cpu_threshold,
        "memory_utilization_percent": memory.percent,
        "is_system_idle": is_idle,
        "recommendation": "Initiate self-optimization routines." if is_idle else "System busy; defer optimization."
    }
    
    return json.dumps(report, indent=2)

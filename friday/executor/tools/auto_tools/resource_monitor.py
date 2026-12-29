
from smolagents import tool
import psutil
import logging

@tool
def system_resource_monitor() -> str:
    """
    Monitors system resource usage (CPU and Memory) and logs warnings if memory exceeds 90%.
    Returns a status report.
    """
    try:
        cpu_usage = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory()
        mem_usage = mem.percent
        
        report = f"System Status: CPU Usage: {cpu_usage}%, Memory Usage: {mem_usage}%"
        
        if mem_usage > 90:
            logging.warning(f"CRITICAL: High Memory Usage detected! {mem_usage}%")
            report += " - WARNING: High memory utilization!"
        
        return report
    except Exception as e:
        return f"Error monitoring resources: {str(e)}"

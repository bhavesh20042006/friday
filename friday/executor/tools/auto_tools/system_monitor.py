
from smolagents import tool
import psutil
import json
import datetime

@tool
def system_monitor(cpu_threshold: float, memory_threshold: float, log_to_file: bool = True) -> str:
    """Monitor real-time CPU and memory usage against specified thresholds.

    Args:
        cpu_threshold: CPU usage percentage threshold (e.g. 80.0).
        memory_threshold: Memory usage percentage threshold (e.g. 85.0).
        log_to_file: Whether to append the metrics to a local system log file.

    Returns:
        JSON string containing current metrics, threshold status, and timestamps.
    """
    cpu_percent = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    mem_percent = mem.percent
    
    cpu_exceeded = cpu_percent > cpu_threshold
    mem_exceeded = mem_percent > memory_threshold
    
    status = {
        "timestamp": datetime.datetime.now().isoformat(),
        "cpu_percent": cpu_percent,
        "cpu_threshold": cpu_threshold,
        "cpu_exceeded": cpu_exceeded,
        "memory_percent": mem_percent,
        "memory_threshold": memory_threshold,
        "memory_exceeded": mem_exceeded,
        "system_healthy": not (cpu_exceeded or mem_exceeded)
    }
    
    if log_to_file:
        log_filename = "data/system_monitor.log"
        import os
        os.makedirs(os.path.dirname(log_filename), exist_ok=True)
        with open(log_filename, "a") as f:
            f.write(json.dumps(status) + "\n")
            
    return json.dumps(status, indent=2)

from smolagents import tool
import psutil
import platform
import datetime

@tool
def advanced_system_diagnostics() -> str:
    """Performs deep hardware telemetry tracking including CPU freq/per-core usage, memory, disk, and network stats.
    """
    cpu_freq = psutil.cpu_freq()
    cpu_percent_per_core = psutil.cpu_percent(interval=1, percpu=True)
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disk = psutil.disk_usage('/')
    net_io = psutil.net_io_counters()
    
    report = {
        "timestamp": str(datetime.datetime.now()),
        "platform": platform.system(),
        "processor": platform.processor(),
        "cpu_freq_current": cpu_freq.current if cpu_freq else None,
        "cpu_percent_per_core": cpu_percent_per_core,
        "memory_total_gb": round(memory.total / (1024**3), 2),
        "memory_available_gb": round(memory.available / (1024**3), 2),
        "memory_percent": memory.percent,
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "disk_free_gb": round(disk.free / (1024**3), 2),
        "disk_percent": disk.percent,
        "net_bytes_sent": net_io.bytes_sent,
        "net_bytes_recv": net_io.bytes_recv
    }
    return str(report)

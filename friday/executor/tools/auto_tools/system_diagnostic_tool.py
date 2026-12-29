from smolagents import tool
import psutil

@tool
def system_diagnostic_tool() -> str:
    """Checks system telemetry (CPU, RAM, Disk) and returns status alerts if thresholds are breached.
    """
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    cpu_percent = psutil.cpu_percent(interval=1)
    
    alerts = []
    if ram.percent > 85.0:
        alerts.append(f"WARNING: High RAM usage at {ram.percent}%")
    if disk.percent > 90.0:
        alerts.append(f"WARNING: High Disk usage at {disk.percent}%")
    if cpu_percent > 90.0:
        alerts.append(f"WARNING: High CPU usage at {cpu_percent}%")
        
    if not alerts:
        return f"System telemetry optimal. CPU: {cpu_percent}%, RAM: {ram.percent}%, Disk: {disk.percent}%"
    else:
        return " | ".join(alerts) + f" (CPU: {cpu_percent}%, RAM: {ram.percent}%, Disk: {disk.percent}%)"

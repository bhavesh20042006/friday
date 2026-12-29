from smolagents import tool
import psutil
import json
import datetime
import os

@tool
def log_system_metrics(output_path: string) -> string:
    """Capture current system CPU, memory, and disk usage metrics and log them to a JSON file.

    Args:
        output_path: Path to save the metrics JSON log file.
    """
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        metrics = {
            "timestamp": datetime.datetime.now().isoformat(),
            "cpu_percent": cpu_percent,
            "cpu_count": cpu_count,
            "memory_total_gb": round(mem.total / (1024**3), 2),
            "memory_used_gb": round(mem.used / (1024**3), 2),
            "memory_percent": mem.percent,
            "disk_total_gb": round(disk.total / (1024**3), 2),
            "disk_used_gb": round(disk.used / (1024**3), 2),
            "disk_percent": disk.percent
        }
        
        # Append or create log
        log_data = []
        if os.path.exists(output_path):
            try:
                with open(output_path, 'r') as f:
                    log_data = json.load(f)
            except Exception:
                log_data = []
        
        log_data.append(metrics)
        with open(output_path, 'w') as f:
            json.dump(log_data, f, indent=2)
            
        return f"Successfully logged system metrics to {output_path}: {json.dumps(metrics)}"
    except Exception as e:
        return f"Error logging metrics: {str(e)}"

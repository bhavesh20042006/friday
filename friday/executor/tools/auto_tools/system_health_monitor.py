
from smolagents import tool
import psutil
import json
import time
from typing import Dict, Any, List

class SystemTelemetryEngine:
    """Advanced host telemetry engine for real-time resource profiling and anomaly detection."""
    
    @staticmethod
    def collect_cpu_metrics() -> tuple:
        cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
        cpu_avg = sum(cpu_percent) / len(cpu_percent) if cpu_percent else 0.0
        return cpu_avg, cpu_percent

    @staticmethod
    def collect_memory_metrics():
        return psutil.virtual_memory()

    @staticmethod
    def collect_disk_metrics(mount_point: str = '/') -> psutil._common.sdiskusage:
        return psutil.disk_usage(mount_point)

    @staticmethod
    def scan_high_resource_processes(cpu_threshold: float = 10.0, mem_threshold: float = 5.0) -> list:
        high_resource_procs = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                pinfo = proc.info
                cpu_p = pinfo.get('cpu_percent') or 0.0
                mem_p = pinfo.get('memory_percent') or 0.0
                if cpu_p > cpu_threshold or mem_p > mem_threshold:
                    high_resource_procs.append(pinfo)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return high_resource_procs

    @classmethod
    def generate_health_report(cls) -> Dict[str, Any]:
        cpu_avg, cpu_percent = cls.collect_cpu_metrics()
        mem = cls.collect_memory_metrics()
        disk = cls.collect_disk_metrics()
        high_resource_procs = cls.scan_high_resource_processes()

        warnings: List[str] = []
        if cpu_avg > 80.0:
            warnings.append("High average CPU utilization detected (>80%). Potential bottleneck.")
        if mem.percent > 85.0:
            warnings.append("High memory utilization detected (>85%). Risk of swap thrashing.")
        if disk.percent > 90.0:
            warnings.append("Disk space critically low (>90% used).")

        health_status = "OPTIMAL"
        if len(warnings) > 0:
            health_status = "WARNING"
        if len(warnings) >= 2 or mem.percent > 95.0 or disk.percent > 95.0:
            health_status = "CRITICAL"

        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "health_status": health_status,
            "cpu_average_usage": cpu_avg,
            "per_cpu_usage": cpu_percent,
            "memory": {
                "total_gb": round(mem.total / (1024**3), 2),
                "available_gb": round(mem.available / (1024**3), 2),
                "percent_used": mem.percent
            },
            "disk": {
                "total_gb": round(disk.total / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "percent_used": disk.percent
            },
            "notable_processes": high_resource_procs[:10],
            "warnings": warnings
        }
        return report

@tool
def monitor_and_predict_system_health() -> str:
    """Monitors system resources (CPU, RAM, Disk, active background processes) 
    and provides a predictive health analysis and anomaly detection report.
    """
    report_dict = SystemTelemetryEngine.generate_health_report()
    return json.dumps(report_dict, indent=2)

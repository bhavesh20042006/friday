from smolagents import tool
import sys
import pkg_resources
import psutil
import json

@tool
def check_python_environment_and_system() -> str:
    """Checks the status of the local Python environment, installed packages, and system idle resources, 
    and logs an optimization report into FRIDAY's memory.
    """
    # Python version
    py_version = sys.version

    # Installed packages count & list
    installed_packages = [pkg.project_name for pkg in pkg_resources.working_set]
    package_count = len(installed_packages)

    # System resources
    cpu_percent = psutil.cpu_percent(interval=1)
    virtual_mem = psutil.virtual_memory()
    disk_usage = psutil.disk_usage('/')

    report = {
        "python_version": py_version,
        "package_count": package_count,
        "cpu_usage_percent": cpu_percent,
        "memory_total_gb": round(virtual_mem.total / (1024**3), 2),
        "memory_available_gb": round(virtual_mem.available / (1024**3), 2),
        "memory_percent": virtual_mem.percent,
        "disk_total_gb": round(disk_usage.total / (1024**3), 2),
        "disk_free_gb": round(disk_usage.free / (1024**3), 2),
        "disk_percent": disk_usage.percent
    }

    report_str = json.dumps(report, indent=2)
    return report_str

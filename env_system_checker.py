
import json
import platform
import psutil

def execute_diagnostics() -> str:
    diagnostic_data = {
        "tool_name": "env_system_checker",
        "status": "ACTIVE",
        "node_os": platform.node(),
        "cpu_load_avg": psutil.getloadavg() if hasattr(psutil, "getloadavg") else [0.0, 0.0, 0.0],
        "active_processes": len(psutil.pids())
    }
    return json.dumps(diagnostic_data, indent=2)

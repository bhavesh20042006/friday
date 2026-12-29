
from smolagents import tool
import psutil
import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

LOG_FILE = Path("system_health.log")
COLLECTION_INTERVAL = 30

def _timestamp_iso():
    return datetime.now(timezone.utc).isoformat()

def _gather_metrics():
    vm = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=None, percpu=True)
    disk = psutil.disk_usage('/')
    net = psutil.net_io_counters(pernic=False)
    return {
        "timestamp": _timestamp_iso(),
        "cpu_percent_per_core": cpu,
        "cpu_percent_average": sum(cpu) / len(cpu) if cpu else 0,
        "memory_total_mb": round(vm.total / (1024 * 1024), 2),
        "memory_used_mb": round(vm.used / (1024 * 1024), 2),
        "memory_percent": vm.percent,
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "disk_used_gb": round(disk.used / (1024 ** 3), 2),
        "disk_percent": disk.percent,
        "network_bytes_sent": net.bytes_sent,
        "network_bytes_recv": net.bytes_recv,
    }

def _append_to_log(entry):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

class SystemHealthReporter:
    def __init__(self, interval=COLLECTION_INTERVAL):
        self.interval = interval
        self._stop_event = threading.Event()
        self._thread = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return "Reporter already running."
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return "Reporter started."

    def stop(self):
        if not self._thread:
            return "Reporter never started."
        self._stop_event.set()
        self._thread.join()
        self._thread = None
        return "Reporter stopped."

    def collect_once(self):
        snap = _gather_metrics()
        _append_to_log(snap)
        return snap

    def _run(self):
        while not self._stop_event.is_set():
            snap = _gather_metrics()
            _append_to_log(snap)
            self._stop_event.wait(self.interval)

_reporter = SystemHealthReporter()

@tool
def system_health_report(action: str) -> str:
    act = action.lower().strip()
    if act == "start":
        return _reporter.start()
    if act == "stop":
        return _reporter.stop()
    if act == "snapshot":
        s = _reporter.collect_once()
        return f"Snapshot @ {s['timestamp']}: CPU {s['cpu_percent_average']:.1f}%, Mem {s['memory_percent']}%, Disk {s['disk_percent']}%."
    return f"Invalid action {action}."

from smolagents import tool
import os
import time
import json
import psutil
from datetime import datetime, timezone

@tool
def profile_backend_memory(duration_seconds: int = 5) -> str:
    """Profiles real-time backend memory usage and resource allocation during idle states using psutil.

    Args:
        duration_seconds: The duration over which to monitor memory fluctuations (default: 5 seconds).

    Returns:
        A JSON string containing peak memory, current memory usage, and process statistics.
    """
    try:
        process = psutil.Process(os.getpid())
        initial_mem = process.memory_info().rss
        peak_rss = initial_mem
        samples = [initial_mem]
        
        start_time = time.time()
        while time.time() - start_time < duration_seconds:
            current_rss = process.memory_info().rss
            if current_rss > peak_rss:
                peak_rss = current_rss
            samples.append(current_rss)
            time.sleep(0.5)
            
        mem_full = process.memory_full_info()
        allocations = [
            f"RSS: {process.memory_info().rss} bytes",
            f"VMS: {getattr(mem_full, 'vms', 0)} bytes",
            f"Threads: {process.num_threads()}"
        ]
        
        report = {
            "status": "success",
            "initial_memory_bytes": initial_mem,
            "peak_memory_bytes": peak_rss,
            "average_memory_bytes": sum(samples) / len(samples) if samples else initial_mem,
            "top_allocations": allocations,
            "duration_seconds": duration_seconds,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        return json.dumps(report, indent=2)
    except Exception as e:
        error_report = {
            "status": f"error: {str(e)}",
            "initial_memory_bytes": 0,
            "peak_memory_bytes": 0,
            "average_memory_bytes": 0.0,
            "top_allocations": [],
            "duration_seconds": duration_seconds,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        return json.dumps(error_report, indent=2)

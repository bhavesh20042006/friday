from smolagents import tool
import psutil
import time
import json

@tool
def monitor_disk_io_telemetry(interval_seconds: int = 1, sample_count: int = 3) -> str:
    """Monitors real-time host disk I/O performance metrics using psutil and logs telemetry.

    Args:
        interval_seconds: Time interval between samples in seconds.
        sample_count: Number of samples to collect.

    Returns:
        A JSON-formatted string containing collected disk I/O metrics across samples.
    """
    telemetry_logs = []
    
    initial_io = psutil.disk_io_counters(perdisk=False)
    time.sleep(interval_seconds)
    
    for sample in range(sample_count):
        current_io = psutil.disk_io_counters(perdisk=False)
        
        if initial_io and current_io:
            read_bytes_delta = current_io.read_bytes - initial_io.read_bytes
            write_bytes_delta = current_io.write_bytes - initial_io.write_bytes
            read_count_delta = current_io.read_count - initial_io.read_count
            write_count_delta = current_io.write_count - initial_io.write_count
            
            sample_data = {
                "sample_index": sample + 1,
                "read_bytes_delta": read_bytes_delta,
                "write_bytes_delta": write_bytes_delta,
                "read_count_delta": read_count_delta,
                "write_count_delta": write_count_delta,
                "timestamp": time.time()
            }
            telemetry_logs.append(sample_data)
            initial_io = current_io
            
        if sample < sample_count - 1:
            time.sleep(interval_seconds)
            
    return json.dumps({
        "status": "success",
        "metric_type": "disk_io_telemetry",
        "samples": telemetry_logs
    }, indent=2)

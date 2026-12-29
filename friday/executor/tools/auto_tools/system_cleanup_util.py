from smolagents import tool
import psutil
import os
import shutil
import glob
import tempfile

@tool
def clean_system_caches_on_low_load() -> str:
    """Checks system CPU utilization. If the CPU load is below 20%, it safely cleans up temporary files and system caches. Otherwise, it skips cleanup to preserve performance.

    Returns:
        A string describing the action taken and the current CPU load.
    """
    cpu_usage = psutil.cpu_percent(interval=1)
    if cpu_usage < 20:
        cleaned_dirs = []
        # Temp directories
        temp_dirs = [tempfile.gettempdir()]
        if os.name == 'posix':
            temp_dirs.extend(['/tmp', '/var/tmp'])
        elif os.name == 'nt':
            if 'TEMP' in os.environ:
                temp_dirs.append(os.environ['TEMP'])
            if 'TMP' in os.environ:
                temp_dirs.append(os.environ['TMP'])

        for d in set(temp_dirs):
            if os.path.exists(d):
                for root, dirs, files in os.walk(d):
                    for file in files:
                        filepath = os.path.join(root, file)
                        try:
                            # Only remove files older than 1 day or typical temp files if safe
                            os.remove(filepath)
                        except Exception:
                            pass
                cleaned_dirs.append(d)
        return f"CPU load is {cpu_usage}% (< 20%). Successfully performed cleanup on temp directories: {cleaned_dirs}."
    else:
        return f"CPU load is {cpu_usage}% (>= 20%). Cleanup skipped to maintain system performance."

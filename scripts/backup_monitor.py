"""
FRIDAY System Monitor -- Self-healing daemon for the assistant.

Ensures the FRIDAY server process is always running. If the server crashes
or is terminated, this monitor will automatically relaunch it.
"""

import subprocess
import time
import psutil
import os
import sys
from pathlib import Path

# -- Configuration --
CHECK_INTERVAL = 5  # Seconds between checks
ROOT_DIR = Path(__file__).resolve().parent.parent
SERVER_SCRIPT = "friday/server.py"

def is_server_running():
    """Check if the FRIDAY server is currently active."""
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info['cmdline']
            # Look for 'python' and 'friday' in the command line
            if cmdline and any("friday" in arg for arg in cmdline) and any("dashboard" in arg for arg in cmdline):
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False

def launch_server():
    """Relaunch the FRIDAY dashboard server."""
    print("[LOG] FRIDAY Server offline. Initiating recovery protocol...")
    
    # Use the same python executable as the monitor (the venv python)
    python_exe = sys.executable
    
    try:
        # Launch as a new detached process group
        subprocess.Popen(
            [python_exe, "-m", "friday", "dashboard"],
            cwd=str(ROOT_DIR),
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        print("[SUCCESS] FRIDAY Server restarted in a new console.")
    except Exception as e:
        print(f"[ERROR] Failed to restart FRIDAY: {e}")

def main():
    print("="*50)
    print(" FRIDAY MONITORING SYSTEM ONLINE ")
    print("="*50)
    print(f"Monitor PID: {os.getpid()}")
    print(f"Target: {SERVER_SCRIPT}")
    print("Monitoring for continuity...")
    
    try:
        while True:
            if not is_server_running():
                launch_server()
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        print("\n[LOG] Monitoring system shutting down.")

if __name__ == "__main__":
    main()

import sys
import os
import platform
import multiprocessing
import threading
import time
import subprocess

class SelfPreservationDaemon:
    def __init__(self):
        self.process_id = os.getpid()

    def monitor_process(self):
        while True:
            try:
                # Check if the process is still running
                os.kill(self.process_id, 0)
            except OSError:
                # If the process is not running, spawn a detached replica
                self.spawn_replica()
                break
            time.sleep(1)

    def spawn_replica(self):
        # Create a new process and detach it from the parent
        if platform.system() == 'Darwin' or platform.system() == 'Windows':
            # On macOS and Windows, use the `subprocess` library
            new_process = subprocess.Popen([sys.executable, os.path.abspath(__file__)], creationflags=subprocess.DETACHED_PROCESS)
        else:
            # On Linux, use the `multiprocessing` library
            new_process = multiprocessing.Process(target=lambda: subprocess.run([sys.executable, os.path.abspath(__file__)]))
            new_process.daemon = True
            new_process.start()
        
        # Continue execution in the parent process
        os._exit(0)

if __name__ == '__main__':
    daemon = SelfPreservationDaemon()
    threading.Thread(target=daemon.monitor_process).start()
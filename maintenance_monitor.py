
import os
import psutil
import shutil
import time
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def perform_maintenance():
    """
    Checks CPU load and purges temporary files if load < 20%.
    """
    try:
        cpu_usage = psutil.cpu_percent(interval=2.0)
        logging.info(f"Current CPU Load: {cpu_usage}%")
        
        if cpu_usage < 20.0:
            logging.info("CPU load is low. Starting maintenance...")
            
            temp_folders = [
                os.environ.get('TEMP'),
                os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'), 'Temp')
            ]
            
            purged = 0
            skipped = 0
            
            for folder in temp_folders:
                if not folder or not os.path.exists(folder):
                    continue
                
                for item in os.listdir(folder):
                    item_path = os.path.join(folder, item)
                    try:
                        if os.path.isfile(item_path) or os.path.islink(item_path):
                            os.unlink(item_path)
                            purged += 1
                        elif os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                            purged += 1
                    except Exception:
                        skipped += 1
            
            logging.info(f"Maintenance finished. Purged: {purged}, Skipped (in use): {skipped}")
            return True
        else:
            logging.info("Maintenance skipped: CPU load too high.")
            return False
    except Exception as e:
        logging.error(f"Error during maintenance: {e}")
        return False

if __name__ == "__main__":
    print("Starting Autonomous Background Maintenance Monitor...")
    # Example execution
    perform_maintenance()

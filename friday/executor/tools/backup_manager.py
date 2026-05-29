"""
FRIDAY Automated Core Backup System.

Allows FRIDAY to compress and back up his own Long-Term Memory
database and system logs securely to prevent data loss.
"""

from __future__ import annotations
import os
import zipfile
import datetime
from pathlib import Path
from smolagents import tool

@tool
def backup_system_core() -> str:
    """
    Creates a secure, compressed backup archive of FRIDAY's entire Long-Term
    Memory database, logs, and configuration data.
    Use this to ensure business continuity and prevent data loss.

    Returns:
        A confirmation message with the absolute path to the backup archive.
    """
    try:
        # Base directories
        project_root = Path(__file__).parent.parent.parent
        data_dir = project_root / "data"
        logs_dir = project_root / "logs"
        backup_dir = project_root / "backups"
        
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"FRIDAY_Core_Backup_{timestamp}.zip"
        backup_path = backup_dir / backup_filename
        
        files_backed_up = 0
        
        with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Backup Data directory (Memory DB, keys, etc.)
            if data_dir.exists():
                for root, _, files in os.walk(data_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        # Add to zip relative to project root
                        arcname = os.path.relpath(file_path, project_root)
                        zipf.write(file_path, arcname)
                        files_backed_up += 1
                        
            # Backup Logs directory
            if logs_dir.exists():
                for root, _, files in os.walk(logs_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, project_root)
                        zipf.write(file_path, arcname)
                        files_backed_up += 1
                        
        size_mb = os.path.getsize(backup_path) / (1024 * 1024)
        
        return (
            f"Core System Backup Complete.\n"
            f"═" * 40 + "\n"
            f"Files Secured: {files_backed_up}\n"
            f"Archive Size:  {size_mb:.2f} MB\n"
            f"Location:      {backup_path}"
        )
        
    except Exception as e:
        return f"System backup failed: {e}"

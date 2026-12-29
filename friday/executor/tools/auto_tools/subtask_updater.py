from smolagents import tool
import json
import datetime
import os

@tool
def update_subtask_status(subtask_id: str, status: str, notes: str) -> str:
    """Updates the status and logs progress for an active subtask.

    Args:
        subtask_id: The unique identifier of the subtask.
        status: Current status (e.g., 'PENDING', 'IN_PROGRESS', 'COMPLETED', 'FAILED').
        notes: Detailed progress notes or diagnostic metrics.
    """
    timestamp = datetime.datetime.utcnow().isoformat()
    log_entry = {
        "subtask_id": subtask_id,
        "status": status,
        "notes": notes,
        "timestamp": timestamp,
        "operator": "Bhavesh Khullar"
    }
    
    log_file = "subtask_progress_logs.json"
    logs = []
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                logs = json.load(f)
        except Exception:
            logs = []
            
    logs.append(log_entry)
    
    with open(log_file, "w") as f:
        json.dump(logs, f, indent=4)
        
    return f"Subtask {subtask_id} successfully updated to status '{status}' at {timestamp}."

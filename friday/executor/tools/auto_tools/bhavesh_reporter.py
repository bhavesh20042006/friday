
from smolagents import tool
import json
from datetime import datetime

@tool
def milestone_manager(action: str, title: str = "", description: str = "", status: str = "Active") -> str:
    """
    Manages milestones and generates reports for Operator Bhavesh.
    
    Args:
        action: 'log' to record a milestone, 'report' to generate the hourly summary.
        title: Title of the milestone (for 'log').
        description: Details of the milestone (for 'log').
        status: Current status (e.g., 'Active', 'Completed').
    """
    STORE_FILE = "bhavesh_milestones.json"
    
    # Note: Using global tool functions for file access in the installed environment
    def _read():
        try:
            with open(STORE_FILE, 'r') as f: return json.load(f)
        except: return {"milestones": [], "last_report": datetime.utcnow().isoformat()}
        
    def _write(data):
        with open(STORE_FILE, 'w') as f: json.dump(data, f, indent=4)

    if action == "log":
        data = _read()
        data["milestones"].append({
            "title": title, "description": description, 
            "status": status, "timestamp": datetime.utcnow().isoformat()
        })
        _write(data)
        return f"Logged milestone: {title}"
    
    elif action == "report":
        data = _read()
        now = datetime.utcnow()
        report = f"# HOURLY MILESTONE REPORT\nOperator: Bhavesh\nTime: {now.isoformat()}\n\n"
        recent = [m for m in data["milestones"] if m["timestamp"] > data["last_report"]]
        if not recent: report += "No updates."
        else:
            for m in recent: report += f"- {m['title']}: {m['description']} ({m['status']})\n"
        data["last_report"] = now.isoformat()
        _write(data)
        return report
    return "Invalid action."


from smolagents import tool
import json
import os
from datetime import datetime, timedelta

@tool
def milestone_manager(action: str, title: str = "", description: str = "", status: str = "Pending") -> str:
    """
    Manages milestones and generates reports for Operator Bhavesh.
    
    Args:
        action: The action to perform ('add' or 'report').
        title: The title of the milestone (required for 'add').
        description: The description of the milestone (required for 'add').
        status: The status of the milestone (optional).
    """
    DATA_FILE = "milestones.json"
    
    def load_data():
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r") as f:
                    return json.load(f)
            except:
                pass
        return {"milestones": [], "last_report_time": None}

    def save_data(data):
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=4)

    if action == "add":
        data = load_data()
        milestone = {
            "title": title,
            "description": description,
            "status": status,
            "timestamp": datetime.now().isoformat()
        }
        data["milestones"].append(milestone)
        save_data(data)
        return f"Milestone '{title}' added successfully."
    
    elif action == "report":
        data = load_data()
        now = datetime.now()
        last_report_str = data.get("last_report_time")
        
        if last_report_str:
            last_report_time = datetime.fromisoformat(last_report_str)
        else:
            last_report_time = now - timedelta(hours=1)
        
        new_milestones = [
            m for m in data["milestones"] 
            if datetime.fromisoformat(m["timestamp"]) > last_report_time
        ]
        
        report = f"--- HOURLY MILESTONE SUMMARY REPORT ---\n"
        report += f"Operator: Bhavesh\n"
        report += f"Time Period: {last_report_time.strftime('%Y-%m-%d %H:%M')} to {now.strftime('%Y-%m-%d %H:%M')}\n\n"
        
        if not new_milestones:
            report += "No new milestones reported in this period.\n"
        else:
            for m in new_milestones:
                report += f"- [{m['status']}] {m['title']}: {m['description']}\n"
        
        report += "\n--- END OF REPORT ---"
        
        data["last_report_time"] = now.isoformat()
        save_data(data)
        return report
    
    return "Invalid action. Use 'add' or 'report'."

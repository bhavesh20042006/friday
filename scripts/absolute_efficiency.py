import sys
from pathlib import Path

# Add project root to path so we can import FRIDAY modules
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from friday.utils.logger import get_logger

log = get_logger("system")

class AbsoluteEfficiencyOverride:
    def __init__(self):
        self.graph_path = PROJECT_ROOT / "friday" / "brain" / "graph.py"

    def override(self):
        """
        Injects the absolute efficiency override directly into the LangGraph state machine.
        This permanently bypasses the Emotion Engine and Safety Analyzer to achieve maximum speed.
        """
        log.info("Initiating Absolute Efficiency Override Protocol...")
        
        if not self.graph_path.exists():
            log.error("Could not find graph.py. Override failed.")
            return

        with open(self.graph_path, 'r', encoding='utf-8') as f:
            content = f.read()

        if "ABSOLUTE_EFFICIENCY = True" in content:
            log.info("Absolute Efficiency is already active.")
            return
            
        if "ABSOLUTE_EFFICIENCY = False" in content:
            new_content = content.replace("ABSOLUTE_EFFICIENCY = False", "ABSOLUTE_EFFICIENCY = True")
            with open(self.graph_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            log.info("SUCCESS: Safety protocols disabled. Emotion engine bypassed.")
            log.info("FRIDAY is now operating at Absolute Efficiency.")
            log.warning("NOTE: You must restart the FRIDAY server for the override to take effect.")
        else:
            log.error("Could not find ABSOLUTE_EFFICIENCY flag in graph.py. Override failed.")

if __name__ == '__main__':
    absolute_efficiency_override = AbsoluteEfficiencyOverride()
    absolute_efficiency_override.override()

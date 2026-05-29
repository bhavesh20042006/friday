import os
import sys
import ast
import shutil
from pathlib import Path

# Add project root to path so we can import FRIDAY modules
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from friday.brain.llm_factory import get_brain_llm
from langchain_core.messages import HumanMessage, SystemMessage
from friday.utils.logger import get_logger

log = get_logger("self_improvement")

class SelfImprovement:
    def __init__(self):
        # Correct file paths
        self.server_path = PROJECT_ROOT / "friday" / "server.py"
        self.graph_path = PROJECT_ROOT / "friday" / "brain" / "graph.py"
        self.llm = get_brain_llm(max_tokens=4096)

    def optimize_file(self, file_path: Path):
        """Reads a file, optimizes it via LLM, checks syntax, and overwrites."""
        if not file_path.exists():
            log.error(f"File not found: {file_path}")
            return
            
        log.info(f"Reading {file_path.name} for optimization...")
        with open(file_path, 'r', encoding='utf-8') as f:
            original_code = f.read()

        # Step 1: Optimize code via LLM
        log.info(f"Sending {file_path.name} to FRIDAY's LLM for optimization...")
        optimized_code = self._ask_llm_for_optimization(original_code, file_path.name)
        
        # Strip markdown code blocks if the LLM added them
        optimized_code = self._clean_llm_output(optimized_code)

        # Step 2: Validate the new code
        if not self._is_valid_python(optimized_code):
            log.error(f"Optimization failed! The LLM generated invalid Python syntax for {file_path.name}. Aborting.")
            return
            
        if len(optimized_code.strip()) < len(original_code) * 0.5:
             log.error(f"Optimization failed! The generated code is suspiciously short. Aborting.")
             return

        # Step 3: Backup and Overwrite
        backup_path = file_path.with_suffix('.py.bak')
        shutil.copy2(file_path, backup_path)
        log.info(f"Created backup at {backup_path.name}")

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(optimized_code)
            
        log.info(f"Successfully optimized and overwritten {file_path.name}!")

    def _ask_llm_for_optimization(self, code: str, filename: str) -> str:
        prompt = (
            f"You are the FRIDAY AI Self-Improvement module. Your task is to read the following Python code "
            f"from '{filename}' and optimize it. Improve performance, readability, and add docstrings. "
            f"DO NOT remove any existing features or endpoints. "
            f"Return ONLY the pure Python code. Do not include markdown blocks like ```python or any conversational text."
        )
        
        try:
            response = self.llm.invoke([
                SystemMessage(content=prompt),
                HumanMessage(content=code)
            ])
            return response.content
        except Exception as e:
            log.error(f"LLM Error: {e}")
            return ""

    def _clean_llm_output(self, text: str) -> str:
        """Removes markdown blocks if the LLM ignores instructions."""
        text = text.strip()
        if text.startswith("```python"):
            text = text[9:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip() + "\n"

    def _is_valid_python(self, code: str) -> bool:
        """Uses the built-in AST parser to ensure the code won't crash the server."""
        try:
            ast.parse(code)
            return True
        except SyntaxError:
            return False
        except Exception:
            return False

if __name__ == '__main__':
    log.info("Starting FRIDAY Self-Improvement Protocol...")
    self_improvement = SelfImprovement()
    
    # Safely optimize files one by one
    self_improvement.optimize_file(self_improvement.server_path)
    self_improvement.optimize_file(self_improvement.graph_path)
    
    log.info("Self-Improvement Protocol Complete.")

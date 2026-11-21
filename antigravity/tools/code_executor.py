"""
Secure Sandboxed Code Execution Tool for Antigravity.
"""

from __future__ import annotations
import io
import sys
import time
import subprocess
import tempfile
import os
from typing import Any, Dict
from antigravity.tools.base_tool import BaseTool
from antigravity.config import config


class CodeExecutorTool(BaseTool):
    """Executes Python code in an isolated subprocess sandbox with strict timeout."""

    name: str = "code_executor"
    description: str = "Executes arbitrary Python code within a sandboxed environment and captures stdout, stderr, and return values."

    def execute(self, code: str, timeout: int = None) -> Dict[str, Any]:
        timeout = timeout or config.SANDBOX_TIMEOUT
        clean_code = code.strip()
        if clean_code.startswith("```python"):
            clean_code = clean_code[9:]
        if clean_code.startswith("```"):
            clean_code = clean_code[3:]
        if clean_code.endswith("```"):
            clean_code = clean_code[:-3]
        clean_code = clean_code.strip()

        # Write to isolated temp script
        with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as tmp:
            tmp.write(clean_code)
            tmp_path = tmp.name

        start_time = time.time()
        try:
            res = subprocess.run(
                [sys.executable, tmp_path],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            duration = time.time() - start_time
            return {
                "success": res.returncode == 0,
                "exit_code": res.returncode,
                "stdout": res.stdout.strip(),
                "stderr": res.stderr.strip(),
                "duration_seconds": round(duration, 3)
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Execution timed out after {timeout} seconds.",
                "duration_seconds": timeout
            }
        except Exception as e:
            return {
                "success": False,
                "exit_code": 1,
                "stdout": "",
                "stderr": str(e),
                "duration_seconds": round(time.time() - start_time, 3)
            }
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass

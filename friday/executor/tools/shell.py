"""
FRIDAY Shell Tool — Execute shell commands for SmolAgents.

Supports scoped working directory selection inside PROJECT_ROOT and extended
build timeouts (up to 300s) for app/game dependency installation and builds.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from smolagents import tool

from friday.config import PROJECT_ROOT
from friday.executor.tools.filesystem import _is_safe_path


@tool
def run_shell_command(command: str, timeout: int = 120, working_dir: str = ".") -> str:
    """
    Execute a shell command inside the workspace and return stdout/stderr output.

    Args:
        command: The shell command to execute (e.g. 'npm run build', 'pytest -q').
        timeout: Maximum execution time in seconds (default 120; 0 runs up to 3600s).
        working_dir: Directory relative to project root (or absolute inside project root).

    Returns:
        The command's stdout, stderr, and exit code.
    """
    try:
        dangerous_commands = [
            "rm ", "rmdir ", "del ", "erase ", "remove-item", "rd ",
            "format ", "shutdown ", "taskkill ", "stop-process", "wmic "
        ]
        if any(cmd in command.lower() for cmd in dangerous_commands):
            return (
                "Error: You are strictly forbidden from executing deletion or high-risk "
                "system administration commands (rm, del, rmdir, format, shutdown, taskkill, stop-process, wmic) in the shell."
            )

        target_cwd = Path(working_dir)
        if not target_cwd.is_absolute():
            target_cwd = PROJECT_ROOT / target_cwd
        target_cwd = target_cwd.resolve()

        if not _is_safe_path(target_cwd) or not target_cwd.exists():
            return f"Error: Invalid or unauthorized working_dir outside project root: {working_dir}"

        raw_timeout = int(timeout)
        safe_timeout = 3600 if raw_timeout <= 0 else max(5, min(3600, raw_timeout))
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=safe_timeout,
            cwd=str(target_cwd),
            encoding="utf-8",
            errors="replace",
        )

        output_parts = []
        if result.stdout:
            output_parts.append(f"STDOUT:\n{result.stdout}")
        if result.stderr:
            output_parts.append(f"STDERR:\n{result.stderr}")
        output_parts.append(f"Exit Code: {result.returncode}")

        output = "\n".join(output_parts)
        if len(output) > 120000:
            head = output[:60000]
            tail = output[-55000:]
            output = f"{head}\n\n... ({len(output) - 115000} middle chars compacted) ...\n\n{tail}"

        return output

    except subprocess.TimeoutExpired:
        return f"Error: Command timed out after {timeout} seconds"
    except Exception as e:
        return f"Error executing command: {e}"

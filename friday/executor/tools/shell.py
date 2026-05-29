"""
FRIDAY Shell Tool — Execute shell commands for SmolAgents.

This tool is ALWAYS flagged as risky by the safety analyzer.
"""

from __future__ import annotations

import subprocess

from smolagents import tool


@tool
def run_shell_command(command: str, timeout: int = 30) -> str:
    """
    Execute a shell command and return the output.

    WARNING: This tool is always flagged as risky by FRIDAY's safety analyzer.
    The user will be asked for approval before execution.

    Args:
        command: The shell command to execute.
        timeout: Maximum execution time in seconds (default 30).

    Returns:
        The command's stdout and stderr output.
    """
    try:
        # Prevent self-deletion and high-risk system commands
        dangerous_commands = [
            "rm ", "rmdir ", "del ", "erase ", "remove-item", "rd ", 
            "format ", "shutdown ", "taskkill ", "stop-process", "wmic "
        ]
        if any(cmd in command.lower() for cmd in dangerous_commands):
            return "Error: You are strictly forbidden from executing deletion or high-risk system administration commands (rm, del, rmdir, format, shutdown, taskkill, stop-process, wmic) in the shell."
            
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=None,  # Use current directory
        )

        output_parts = []
        if result.stdout:
            output_parts.append(f"STDOUT:\n{result.stdout}")
        if result.stderr:
            output_parts.append(f"STDERR:\n{result.stderr}")
        output_parts.append(f"Exit Code: {result.returncode}")

        output = "\n".join(output_parts)

        # Truncate very long output
        if len(output) > 10000:
            output = output[:10000] + "\n\n... (output truncated)"

        return output

    except subprocess.TimeoutExpired:
        return f"Error: Command timed out after {timeout} seconds"
    except Exception as e:
        return f"Error executing command: {e}"

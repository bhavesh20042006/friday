"""
FRIDAY System Tools — System information and clipboard for SmolAgents.
"""

from __future__ import annotations

import platform

from smolagents import tool


@tool
def get_system_info() -> str:
    """
    Get detailed system information including OS, CPU, RAM, and disk usage.

    Returns:
        Formatted system information string.
    """
    import os
    import shutil

    info = []
    info.append(f"OS: {platform.system()} {platform.release()} ({platform.version()})")
    info.append(f"Machine: {platform.machine()}")
    info.append(f"Processor: {platform.processor()}")
    info.append(f"Python: {platform.python_version()}")
    info.append(f"Hostname: {platform.node()}")

    # CPU count
    cpu_count = os.cpu_count()
    info.append(f"CPU Cores: {cpu_count}")

    # Disk usage
    try:
        total, used, free = shutil.disk_usage("/")
        info.append(f"Disk Total: {total / (1024**3):.1f} GB")
        info.append(f"Disk Used: {used / (1024**3):.1f} GB ({used/total*100:.1f}%)")
        info.append(f"Disk Free: {free / (1024**3):.1f} GB")
    except Exception:
        pass

    # Memory (if psutil available)
    try:
        import psutil
        mem = psutil.virtual_memory()
        info.append(f"RAM Total: {mem.total / (1024**3):.1f} GB")
        info.append(f"RAM Used: {mem.used / (1024**3):.1f} GB ({mem.percent}%)")
        info.append(f"RAM Available: {mem.available / (1024**3):.1f} GB")
    except ImportError:
        info.append("RAM: psutil not installed, cannot read memory info")

    return "\n".join(info)


@tool
def get_clipboard_content() -> str:
    """
    Read the current content of the system clipboard.

    Returns:
        The clipboard text content, or an error message.
    """
    try:
        import subprocess
        result = subprocess.run(
            ["powershell", "-command", "Get-Clipboard"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip() or "(clipboard is empty)"
        return f"Error reading clipboard: {result.stderr}"
    except Exception as e:
        return f"Error reading clipboard: {e}"

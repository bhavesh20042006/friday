"""
FRIDAY External IDE Bridge & Frameless Native Desktop App Launcher.

Capabilities:
  - Generates MCP client configurations for VS Code (.vscode/mcp.json),
    Cursor (.cursor/mcp.json), and Antigravity/Windsurf pointing at `friday mcp-serve`
  - Launches FRIDAY HUD inside a native chromeless Desktop App window (`friday desktop`)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from smolagents import tool

from friday.config import PROJECT_ROOT
from friday.utils.logger import get_logger

log = get_logger("ide_bridge")


def _venv_python() -> str:
    vp = PROJECT_ROOT / "venv" / "Scripts" / ("python.exe" if sys.platform == "win32" else "python")
    if vp.exists():
        return str(vp)
    return sys.executable


def _detect_browser_binary() -> str | None:
    if sys.platform == "win32":
        candidates = [
            Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft/Edge/Application/msedge.exe",
            Path(os.environ.get("PROGRAMFILES", "")) / "Microsoft/Edge/Application/msedge.exe",
            Path(os.environ.get("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
        ]
        for c in candidates:
            if c.exists():
                return str(c)
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser"):
        hit = shutil.which(name)
        if hit:
            return hit
    return None


def connect_editor_configs(target: str = "vscode") -> Dict[str, Any]:
    """Write or merge FRIDAY MCP Server configuration into workspace editor configs (.vscode, .cursor, .friday)."""
    py_exe = _venv_python()
    server_entry = {
        "type": "stdio",
        "command": py_exe,
        "args": ["-m", "friday", "mcp-serve"],
        "cwd": str(PROJECT_ROOT),
    }
    created: List[str] = []
    mode = (target or "vscode").lower().strip()

    if mode in ("vscode", "all"):
        vdir = PROJECT_ROOT / ".vscode"
        vdir.mkdir(parents=True, exist_ok=True)
        vfile = vdir / "mcp.json"
        existing: Dict[str, Any] = {}
        if vfile.exists():
            try:
                existing = json.loads(vfile.read_text(encoding="utf-8"))
            except Exception:
                existing = {}
        servers = existing.setdefault("servers", {})
        servers["friday"] = server_entry
        vfile.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        created.append(vfile.relative_to(PROJECT_ROOT).as_posix())

    if mode in ("cursor", "antigravity", "all"):
        cdir = PROJECT_ROOT / (".cursor" if mode == "cursor" else ".friday")
        cdir.mkdir(parents=True, exist_ok=True)
        cfile = cdir / ("mcp.json" if mode == "cursor" else "external_mcp_export.json")
        existing = {}
        if cfile.exists():
            try:
                existing = json.loads(cfile.read_text(encoding="utf-8"))
            except Exception:
                existing = {}
        mcp_servers = existing.setdefault("mcpServers", {})
        mcp_servers["friday"] = {
            "command": py_exe,
            "args": ["-m", "friday", "mcp-serve"],
            "cwd": str(PROJECT_ROOT),
        }
        cfile.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        created.append(cfile.relative_to(PROJECT_ROOT).as_posix())

    return {
        "status": "connected",
        "target": mode,
        "configs_written": created,
        "command": f'"{py_exe}" -m friday mcp-serve',
    }


def launch_desktop_app(port: int = 5000, dry_run: bool = False) -> Dict[str, Any]:
    """Launch FRIDAY HUD as a standalone frameless OS desktop window using Edge/Chrome --app mode."""
    browser = _detect_browser_binary()
    url = f"http://127.0.0.1:{int(port)}/"
    if dry_run:
        return {
            "status": "ready" if browser else "no_app_browser_found",
            "browser": browser or "default_webbrowser",
            "url": url,
            "mode": "frameless_desktop_app" if browser else "browser_tab",
        }
    if browser:
        subprocess.Popen([browser, f"--app={url}", "--window-size=1520,920"], cwd=str(PROJECT_ROOT))
        return {"status": "launched", "browser": browser, "url": url, "mode": "frameless_desktop_app"}
    import webbrowser
    webbrowser.open(url)
    return {"status": "launched", "browser": "default_webbrowser", "url": url, "mode": "browser_tab"}


@tool
def list_ide_integrations() -> str:
    """
    Inspect FRIDAY external IDE integrations (.vscode/mcp.json, .cursor/mcp.json, desktop window readiness).

    Returns:
        JSON status of IDE bridges and desktop launcher readiness.
    """
    vscode_cfg = PROJECT_ROOT / ".vscode" / "mcp.json"
    cursor_cfg = PROJECT_ROOT / ".cursor" / "mcp.json"
    desktop_probe = launch_desktop_app(port=5000, dry_run=True)
    return json.dumps(
        {
            "vscode_mcp_configured": vscode_cfg.exists(),
            "cursor_mcp_configured": cursor_cfg.exists(),
            "friday_mcp_endpoint": "http://127.0.0.1:5000/mcp",
            "friday_stdio_command": f'"{_venv_python()}" -m friday mcp-serve',
            "desktop_window": desktop_probe,
        },
        indent=2,
    )


@tool
def connect_external_ide(editor: str = "vscode") -> str:
    """
    Write ready-to-use MCP bridge configs for external desktop IDEs (VS Code, Cursor, Antigravity, or all).

    Args:
        editor: Target IDE ('vscode', 'cursor', 'antigravity', or 'all').

    Returns:
        JSON report of created config files and stdio command.
    """
    res = connect_editor_configs(target=editor)
    return json.dumps(res, indent=2)

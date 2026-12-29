"""
FRIDAY Plugin Bundles & Curated Marketplace Catalog.

Supports packaged plugin bundles under .friday/plugins/<name>/plugin.json
and .agents/plugins/<name>/plugin.json containing skills, rules, hooks,
MCP server definitions, and Python @tool modules.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

from smolagents import tool

from friday.config import PROJECT_ROOT
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("plugins.bundles")

PLUGINS_ROOT = PROJECT_ROOT / ".friday" / "plugins"
ALT_PLUGINS_ROOT = PROJECT_ROOT / ".agents" / "plugins"
PLUGINS_STATE_FILE = PLUGINS_ROOT / "_state.json"
_BUNDLE_LOCK = threading.Lock()

BUILTIN_CATALOG: Dict[str, Dict[str, Any]] = {
    "security-auditor": {
        "id": "security-auditor",
        "name": "Security & SAIF Auditor Pack",
        "version": "1.0.0",
        "description": "Adds secret-leak scanning rules, pre-commit safety hooks, and audit checklist skill.",
        "rule": (
            "# Security & Secret Hygiene\n"
            "Never hardcode API keys, private tokens, or credentials inside tracked source files. "
            "Always read secrets via environment variables or settings."
        ),
        "skill": {
            "name": "security_audit",
            "description": "Run secret scan, shell safety check, and dependency review before shipping changes.",
            "steps": "## Checklist\n1. Search repo for plaintext tokens/keys.\n2. Run static diagnostics.\n3. Record verification report.",
        },
        "hook": None,
        "mcp_server": None,
    },
    "webapp-pro-kit": {
        "id": "webapp-pro-kit",
        "name": "Full-Stack Web & React Studio Kit",
        "version": "1.0.0",
        "description": "Enforces responsive UI accessibility, zero console errors, and Chromium smoke checks on every build.",
        "rule": (
            "# Full-Stack UI Standard\n"
            "Every web app built in projects/ must expose clear semantic headings, zero console errors, "
            "and pass live Chromium verification before final completion."
        ),
        "skill": {
            "name": "webapp_polish",
            "description": "Polish UI responsiveness, keyboard navigation, and offline resilience on React/HTML5 apps.",
            "steps": "## Checklist\n1. Build production bundle.\n2. Test mobile & desktop viewports in Chromium.\n3. Confirm zero 4xx/5xx responses.",
        },
        "hook": None,
        "mcp_server": None,
    },
    "game-arcade-60fps": {
        "id": "game-arcade-60fps",
        "name": "60FPS Game Physics & Canvas Pack",
        "version": "1.0.0",
        "description": "Adds delta-time game loop rules, immediate first-frame paint guarantees, and Web Audio synthesis patterns.",
        "rule": (
            "# 60FPS Game Standard\n"
            "All Canvas/Three.js games must clamp delta-time (`min(dt, 0.05)`), render an animated "
            "frame immediately on initial load, and support keyboard + restart controls."
        ),
        "skill": {
            "name": "arcade_game_qa",
            "description": "Verify canvas pixel rendering, keyboard controls, collision state, and HUD score counters.",
            "steps": "## QA Steps\n1. Open live game URL.\n2. Assert non-blank canvas pixels.\n3. Send keyhold events and verify state transitions.",
        },
        "hook": None,
        "mcp_server": None,
    },
    "friday-self-mcp": {
        "id": "friday-self-mcp",
        "name": "Bidirectional Self-MCP Loopback",
        "version": "1.0.0",
        "description": "Exposes FRIDAY's stdio MCP Server definition ready for external IDEs or recursive loopback tests.",
        "rule": "",
        "skill": None,
        "hook": None,
        "mcp_server": {
            "name": "friday_self",
            "command": "python",
            "args": ["-m", "friday", "mcp-serve"],
            "enabled": False,
        },
    },
    "qa-regression-guardian": {
        "id": "qa-regression-guardian",
        "name": "QA Regression Guardian",
        "version": "1.0.0",
        "description": "Installs a persistent AST/syntax check skill and post-edit verification workflow.",
        "rule": (
            "# Verification Before Completion\n"
            "Never report code edits complete until diagnostics and relevant tests pass cleanly."
        ),
        "skill": {
            "name": "regression_gate",
            "description": "Run AST/TS diagnostics and pytest before finalizing multi-file changes.",
            "steps": "## Verification Gate\n1. Run `run_diagnostics`.\n2. Run `run_verification_suite`.\n3. Inspect `git_diff_inspect`.",
        },
        "hook": None,
        "mcp_server": None,
    },
}


def _load_state() -> Dict[str, Any]:
    PLUGINS_ROOT.mkdir(parents=True, exist_ok=True)
    if not PLUGINS_STATE_FILE.exists():
        return {"installed": {}}
    try:
        data = json.loads(PLUGINS_STATE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"installed": {}}
    except Exception:
        return {"installed": {}}


def _save_state(state: Dict[str, Any]) -> None:
    PLUGINS_ROOT.mkdir(parents=True, exist_ok=True)
    PLUGINS_STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def list_installed_bundles() -> List[Dict[str, Any]]:
    state = _load_state()
    installed_map = state.get("installed", {})
    found: Dict[str, Dict[str, Any]] = {}

    for root in (PLUGINS_ROOT, ALT_PLUGINS_ROOT):
        if not root.exists():
            continue
        for pdir in sorted(root.iterdir()):
            manifest = pdir / "plugin.json"
            if not pdir.is_dir() or not manifest.exists():
                continue
            try:
                meta = json.loads(manifest.read_text(encoding="utf-8"))
                pid = str(meta.get("id") or pdir.name)
                if pid in found:
                    continue
                rec = installed_map.get(pid, {})
                found[pid] = {
                    **meta,
                    "id": pid,
                    "enabled": bool(rec.get("enabled", meta.get("enabled", True))),
                    "path": str(pdir.relative_to(PROJECT_ROOT).as_posix()),
                }
            except Exception:
                pass
    return list(found.values())


def load_enabled_bundle_tools() -> list:
    """Dynamically load any Python @tool functions exported by enabled plugin bundles."""
    tools = []
    for bundle in list_installed_bundles():
        if not bundle.get("enabled", True):
            continue
        bdir = PROJECT_ROOT / bundle["path"]
        tools_dir = bdir / "tools"
        if not tools_dir.exists():
            continue
        for pyf in sorted(tools_dir.glob("*.py")):
            if pyf.name.startswith("__"):
                continue
            try:
                spec = importlib.util.spec_from_file_location(f"friday_bundle_{bundle['id']}_{pyf.stem}", pyf)
                if not spec or not spec.loader:
                    continue
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                for attr_name in dir(mod):
                    attr = getattr(mod, attr_name)
                    if hasattr(attr, "_is_tool") or (hasattr(attr, "name") and hasattr(attr, "description") and callable(attr)):
                        tools.append(attr)
            except Exception as exc:
                log.warning(f"Failed loading plugin bundle tool {pyf}: {exc}")
    return tools


@tool
def search_plugin_catalog(query: str = "") -> str:
    """
    Search FRIDAY's curated plugin & skill bundle catalog by keyword.

    Args:
        query: Search term (leave empty to browse the full catalog).

    Returns:
        JSON array of catalog entries with installation status.
    """
    q = (query or "").strip().lower()
    installed_ids = {b["id"]: b for b in list_installed_bundles()}
    matches = []
    for pid, item in BUILTIN_CATALOG.items():
        hay = f"{item['id']} {item['name']} {item['description']}".lower()
        if q and q not in hay:
            continue
        inst = installed_ids.get(pid)
        matches.append({
            "id": item["id"],
            "name": item["name"],
            "version": item["version"],
            "description": item["description"],
            "installed": bool(inst),
            "enabled": bool(inst.get("enabled", False)) if inst else False,
        })
    return json.dumps(matches, indent=2)


@tool
def install_plugin_bundle(bundle_id: str) -> str:
    """
    Install a plugin bundle from FRIDAY's catalog into .friday/plugins/<bundle_id>/,
    activating its rule, skill, MCP server, or Python tools cleanly.

    Args:
        bundle_id: Catalog ID (e.g. 'security-auditor', 'webapp-pro-kit', 'game-arcade-60fps').

    Returns:
        JSON status of the installed plugin bundle.
    """
    pid = (bundle_id or "").strip().lower()
    spec = BUILTIN_CATALOG.get(pid)
    if not spec:
        return json.dumps({"error": f"Unknown catalog bundle '{bundle_id}'", "available": list(BUILTIN_CATALOG.keys())})

    with _BUNDLE_LOCK:
        bdir = PLUGINS_ROOT / pid
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "plugin.json").write_text(
            json.dumps({
                "id": pid,
                "name": spec["name"],
                "version": spec["version"],
                "description": spec["description"],
                "enabled": True,
                "installed_at": time.time(),
            }, indent=2),
            encoding="utf-8",
        )

        if spec.get("rule"):
            from friday.executor.tools.skills_workflows import create_project_rule
            create_project_rule(f"plugin_{pid}", spec["rule"])

        if spec.get("skill"):
            from friday.executor.tools.skills_workflows import create_skill
            sk = spec["skill"]
            create_skill(sk["name"], sk["description"], sk["steps"])

        if spec.get("mcp_server"):
            from friday.integrations.mcp_client import get_mcp_client
            mc = spec["mcp_server"]
            get_mcp_client().add_server(mc["name"], mc["command"], mc.get("args", []), enabled=bool(mc.get("enabled", False)))

        state = _load_state()
        state.setdefault("installed", {})[pid] = {"enabled": True, "installed_at": time.time()}
        _save_state(state)

    event_bus.emit("plugin_installed", {"bundle_id": pid, "name": spec["name"]})
    return json.dumps({"status": "installed", "bundle_id": pid, "name": spec["name"], "enabled": True}, indent=2)


@tool
def list_plugin_bundles() -> str:
    """
    List all installed FRIDAY & Antigravity-format plugin bundles and their enabled state.

    Returns:
        JSON array of installed plugin bundles.
    """
    return json.dumps(list_installed_bundles(), indent=2)


@tool
def toggle_plugin_bundle(bundle_id: str, enabled: bool = True) -> str:
    """
    Enable, disable, or uninstall/toggle a plugin bundle cleanly.

    Args:
        bundle_id: Installed bundle identifier.
        enabled: True to enable, False to disable.

    Returns:
        Updated bundle JSON state.
    """
    pid = (bundle_id or "").strip().lower()
    with _BUNDLE_LOCK:
        bdir = PLUGINS_ROOT / pid
        manifest = bdir / "plugin.json"
        if not manifest.exists():
            return json.dumps({"error": f"Plugin bundle '{pid}' is not installed."})
        meta = json.loads(manifest.read_text(encoding="utf-8"))
        meta["enabled"] = bool(enabled)
        manifest.write_text(json.dumps(meta, indent=2), encoding="utf-8")

        state = _load_state()
        state.setdefault("installed", {})[pid] = {"enabled": bool(enabled), "updated_at": time.time()}
        _save_state(state)

    event_bus.emit("plugin_toggled", {"bundle_id": pid, "enabled": bool(enabled)})
    return json.dumps({"bundle_id": pid, "enabled": bool(enabled)}, indent=2)


@tool
def uninstall_plugin_bundle(bundle_id: str) -> str:
    """
    Uninstall an installed plugin bundle cleanly, removing its directory, plugin rule, and registry state.

    Args:
        bundle_id: Installed bundle identifier to uninstall.

    Returns:
        JSON confirmation of uninstallation.
    """
    pid = (bundle_id or "").strip().lower()
    removed = False
    with _BUNDLE_LOCK:
        bdir = PLUGINS_ROOT / pid
        if bdir.exists():
            shutil.rmtree(bdir, ignore_errors=True)
            removed = True
        rule_file = PROJECT_ROOT / ".friday" / "rules" / f"plugin_{pid}.md"
        if rule_file.exists():
            rule_file.unlink()
        state = _load_state()
        if pid in state.get("installed", {}):
            state["installed"].pop(pid, None)
            _save_state(state)
            removed = True
    event_bus.emit("plugin_uninstalled", {"bundle_id": pid, "removed": removed})
    return json.dumps({"bundle_id": pid, "uninstalled": removed}, indent=2)

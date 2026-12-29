"""
FRIDAY Lifecycle Hooks Engine (.friday/hooks.json & .agents/hooks.json).

Provides deterministic pre/post-tool and workflow lifecycle interception:
  - Events: pre_tool, post_tool, on_error, on_workflow, on_build
  - Matcher support: wildcard '*' or fnmatch/substring pattern against tool_name/target
  - Exit code 2 from a pre_tool hook cleanly blocks an unwanted tool call
  - Automatic EventBus streaming for Cockpit observability
"""

from __future__ import annotations

import fnmatch
import functools
import json
import os
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from smolagents import tool

from friday.config import PROJECT_ROOT
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("hooks")

HOOKS_FILE = PROJECT_ROOT / ".friday" / "hooks.json"
ALT_HOOKS_FILE = PROJECT_ROOT / ".agents" / "hooks.json"
_HOOK_LOCK = threading.Lock()


@dataclass
class HookDefinition:
    hook_id: str
    event: str  # pre_tool | post_tool | on_error | on_workflow | on_build
    name: str
    command: str
    matcher: str = "*"
    enabled: bool = True
    timeout_sec: int = 15
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def load_hooks() -> List[Dict[str, Any]]:
    HOOKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    items: List[Dict[str, Any]] = []
    seen_ids = set()
    for path in (HOOKS_FILE, ALT_HOOKS_FILE):
        if not path.exists():
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            rows = raw.get("hooks", []) if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
            for idx, r in enumerate(rows):
                if not isinstance(r, dict) or not r.get("command"):
                    continue
                hid = str(r.get("hook_id") or f"hook_{path.stem}_{idx}")
                if hid in seen_ids:
                    continue
                seen_ids.add(hid)
                items.append({
                    "hook_id": hid,
                    "event": str(r.get("event", "pre_tool")).lower().strip(),
                    "name": str(r.get("name", hid)),
                    "command": str(r.get("command", "")),
                    "matcher": str(r.get("matcher", "*")),
                    "enabled": bool(r.get("enabled", True)),
                    "timeout_sec": int(r.get("timeout_sec", 15)),
                    "created_at": float(r.get("created_at", time.time())),
                })
        except Exception as e:
            log.warning(f"Failed loading hooks from {path}: {e}")
    return items


def _save_hooks(hooks: List[Dict[str, Any]]) -> None:
    HOOKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    HOOKS_FILE.write_text(json.dumps({"hooks": hooks}, indent=2), encoding="utf-8")


def _matches(matcher: str, subject: str) -> bool:
    pat = (matcher or "*").strip()
    if pat in ("", "*"):
        return True
    return fnmatch.fnmatch(subject, pat) or (pat.lower() in subject.lower())


def run_hooks(event: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """Execute matching hooks for an event. Returns {'blocked': bool, 'reason': str, 'results': list}."""
    ev = event.lower().strip()
    subject = str(context.get("tool_name") or context.get("target") or context.get("name") or "*")
    hooks = [h for h in load_hooks() if h.get("enabled", True) and h.get("event") == ev and _matches(h.get("matcher", "*"), subject)]
    if not hooks:
        return {"blocked": False, "reason": "", "results": []}

    results: List[Dict[str, Any]] = []
    blocked = False
    block_reason = ""
    payload_json = json.dumps({"event": ev, **context}, default=str)

    for h in hooks:
        env = os.environ.copy()
        env["FRIDAY_HOOK_EVENT"] = ev
        env["FRIDAY_HOOK_TOOL"] = subject
        env["FRIDAY_HOOK_CONTEXT"] = payload_json[:8000]
        try:
            proc = subprocess.run(
                h["command"],
                input=payload_json,
                cwd=str(PROJECT_ROOT),
                shell=True,
                env=env,
                capture_output=True,
                text=True,
                timeout=max(2, min(60, int(h.get("timeout_sec", 15)))),
                encoding="utf-8",
                errors="replace",
            )
            out = (proc.stdout or "").strip()
            err = (proc.stderr or "").strip()
            rec = {
                "hook_id": h["hook_id"],
                "name": h["name"],
                "exit_code": proc.returncode,
                "stdout": out[:500],
                "stderr": err[:300],
            }
            results.append(rec)
            # Exit code 2 (Antigravity/Claude convention) OR {"block": true} blocks pre_tool
            is_json_block = False
            if out.startswith("{"):
                try:
                    is_json_block = bool(json.loads(out).get("block"))
                except Exception:
                    pass
            if ev == "pre_tool" and (proc.returncode == 2 or is_json_block):
                blocked = True
                block_reason = out or err or f"Blocked by lifecycle hook '{h['name']}'"
                event_bus.emit("hook_blocked", {"hook": h["name"], "tool": subject, "reason": block_reason[:200]})
                break
        except Exception as exc:
            results.append({"hook_id": h["hook_id"], "name": h["name"], "error": str(exc)})

    return {"blocked": blocked, "reason": block_reason, "results": results}


def wrap_tool_with_hooks(tool_obj: Any) -> Any:
    """Wrap a SmolAgents tool.forward once with pre_tool / post_tool / on_error lifecycle hooks & live SSE telemetry."""
    if getattr(tool_obj, "_friday_hooks_wrapped", False):
        return tool_obj
    orig_forward = getattr(tool_obj, "forward", None)
    if not callable(orig_forward):
        return tool_obj

    tool_name = getattr(tool_obj, "name", type(tool_obj).__name__)

    @functools.wraps(orig_forward)
    def _hooked_forward(*args: Any, **kwargs: Any) -> Any:
        preview = {
            "args_len": len(args),
            "keys": list(kwargs.keys())[:8],
            "args_preview": (str(kwargs) or str(args))[:240],
        }
        pre = run_hooks("pre_tool", {"tool_name": tool_name, **preview})
        if pre.get("blocked"):
            return f"Blocked by FRIDAY lifecycle hook: {pre.get('reason', 'Policy denied')}"

        t0 = time.time()
        event_bus.emit("tool_call_start", {"tool": tool_name, "preview": preview["args_preview"][:120]})
        try:
            res = orig_forward(*args, **kwargs)
            dur = round(time.time() - t0, 3)
            run_hooks("post_tool", {"tool_name": tool_name, "duration_sec": dur, "result_preview": str(res)[:300]})
            event_bus.emit("tool_call_done", {"tool": tool_name, "duration_sec": dur})
            return res
        except Exception as exc:
            dur = round(time.time() - t0, 3)
            run_hooks("on_error", {"tool_name": tool_name, "duration_sec": dur, "error": str(exc)})
            event_bus.emit("tool_call_error", {"tool": tool_name, "error": str(exc)[:200]})
            raise

    tool_obj.forward = _hooked_forward
    tool_obj._friday_hooks_wrapped = True
    return tool_obj


@tool
def register_lifecycle_hook(
    event: str,
    name: str,
    command: str,
    matcher: str = "*",
) -> str:
    """
    Register a persistent lifecycle hook in .friday/hooks.json to run before/after tool calls or workflows.
    For 'pre_tool' hooks, returning exit code 2 (or JSON '{"block": true}') cancels the tool call cleanly.

    Args:
        event: 'pre_tool', 'post_tool', 'on_error', 'on_workflow', or 'on_build'.
        name: Short descriptive hook name.
        command: Shell command to run (receives JSON payload on stdin & FRIDAY_HOOK_* env vars).
        matcher: Tool name glob or '*' for all tools (e.g. 'run_shell_command', '*_file*').

    Returns:
        JSON record of the saved hook.
    """
    ev = event.lower().strip()
    if ev not in ("pre_tool", "post_tool", "on_error", "on_workflow", "on_build"):
        return f"Error: Unsupported hook event '{event}'. Use pre_tool, post_tool, on_error, on_workflow, or on_build."

    rec = HookDefinition(
        hook_id=f"hook_{uuid.uuid4().hex[:8]}",
        event=ev,
        name=name.strip() or "hook",
        command=command.strip(),
        matcher=matcher.strip() or "*",
    ).to_dict()

    with _HOOK_LOCK:
        items = load_hooks()
        items.append(rec)
        _save_hooks(items)

    event_bus.emit("hook_registered", {"hook_id": rec["hook_id"], "event": ev, "name": rec["name"]})
    return json.dumps(rec, indent=2)


@tool
def list_lifecycle_hooks() -> str:
    """
    List all registered lifecycle hooks from .friday/hooks.json and .agents/hooks.json.

    Returns:
        JSON array of configured lifecycle hooks.
    """
    return json.dumps(load_hooks(), indent=2)


@tool
def remove_lifecycle_hook(hook_id: str) -> str:
    """
    Remove a lifecycle hook by hook_id from .friday/hooks.json.

    Args:
        hook_id: The hook_id returned by register_lifecycle_hook or list_lifecycle_hooks.

    Returns:
        Confirmation message.
    """
    with _HOOK_LOCK:
        items = load_hooks()
        kept = [h for h in items if h.get("hook_id") != hook_id]
        if len(kept) == len(items):
            return f"No hook found with hook_id '{hook_id}'."
        _save_hooks(kept)
    return f"Removed lifecycle hook '{hook_id}'."

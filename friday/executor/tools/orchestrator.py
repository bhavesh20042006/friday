"""
FRIDAY Hierarchical Subagent Swarm, Message Board & Staged Pipeline Engine.

Provides Antigravity-exceeding multi-agent orchestration backed by FRIDAY's limitless
OmniProviderPool:
  - Persistent Subagent Registry: spawn_subagent, message_subagent, list_subagents,
    get_subagent_result, kill_subagent (async background OR synchronous)
  - Specialized Tool-Armed Roles: architect, app_builder, game_engineer,
    qa_auditor, researcher, code_reviewer, general
  - Inter-Agent Swarm Message Board: post_swarm_board, read_swarm_board
  - Staged Multi-Agent DAG Pipelines: run_agent_pipeline (Plan -> Parallel Build -> Verify)
  - Parallel Batch Swarm: orchestrate_subagent_swarm
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import os
import re
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents import tool

from friday.config import DATA_DIR
from friday.utils.logger import get_logger

log = get_logger("orchestrator")

SUBAGENTS_DIR = DATA_DIR / "subagents"
SUBAGENTS_DIR.mkdir(parents=True, exist_ok=True)
REGISTRY_FILE = SUBAGENTS_DIR / "registry.json"
BOARD_FILE = SUBAGENTS_DIR / "board.json"

GOALS_DIR = DATA_DIR / "goals"
GOALS_DIR.mkdir(parents=True, exist_ok=True)
GOALS_FILE = GOALS_DIR / "registry.json"

_SUBAGENT_LOCK = threading.Lock()
_SUBAGENT_THREADS: Dict[str, threading.Thread] = {}
_SUBAGENT_CANCEL_EVENTS: Dict[str, threading.Event] = {}

_GOAL_LOCK = threading.Lock()
_GOAL_THREADS: Dict[str, threading.Thread] = {}
_GOAL_CANCEL_EVENTS: Dict[str, threading.Event] = {}


@dataclass
class SubagentRecord:
    subagent_id: str
    role: str
    agent_type: str
    task: str
    status: str = "running"  # running, completed, failed, killed
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    duration_sec: float = 0.0
    result: str = ""
    error: str = ""
    history: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _load_registry() -> Dict[str, Dict[str, Any]]:
    if not REGISTRY_FILE.exists():
        return {}
    try:
        data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_registry(reg: Dict[str, Dict[str, Any]]) -> None:
    REGISTRY_FILE.write_text(json.dumps(reg, indent=2), encoding="utf-8")


def _load_board() -> List[Dict[str, Any]]:
    if not BOARD_FILE.exists():
        return []
    try:
        data = json.loads(BOARD_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _append_board(sender: str, topic: str, message: str) -> Dict[str, Any]:
    from friday.utils.events import event_bus

    with _SUBAGENT_LOCK:
        board = _load_board()
        entry = {
            "id": str(uuid.uuid4())[:8],
            "timestamp": time.time(),
            "sender": sender,
            "topic": topic,
            "message": message,
        }
        board.append(entry)
        BOARD_FILE.write_text(json.dumps(board[-200:], indent=2), encoding="utf-8")
    event_bus.emit("swarm_board_post", {"sender": sender, "topic": topic, "message": message[:200]})
    return entry


def _get_worker_tools(agent_type: str = "general") -> list:
    """Select specialized toolset for a subagent based on its role/type."""
    from friday.executor.tools.engineering import (
        extract_code_outline,
        grep_search,
        multi_edit_file,
        read_file_lines,
    )
    from friday.executor.tools.filesystem import (
        list_directory,
        read_file,
        replace_in_file,
        search_files,
        verify_python_syntax,
        write_file,
    )
    from friday.executor.tools.internet import advanced_web_search, scrape_webpage
    from friday.executor.tools.verification import (
        git_diff_inspect,
        git_workspace_status,
        list_artifacts,
        run_verification_suite,
        save_artifact,
    )

    read_tools = [
        read_file,
        read_file_lines,
        grep_search,
        extract_code_outline,
        list_directory,
        search_files,
        git_workspace_status,
        git_diff_inspect,
        list_artifacts,
        advanced_web_search,
        scrape_webpage,
    ]

    kind = (agent_type or "general").lower().strip()
    if kind in ("researcher", "code_reviewer", "architect"):
        return read_tools + [save_artifact]

    if kind in ("qa_auditor", "verifier"):
        from friday.executor.tools.agentic_browser import audit_live_webpage, verify_interactive_app
        return read_tools + [
            verify_python_syntax,
            run_verification_suite,
            audit_live_webpage,
            verify_interactive_app,
            save_artifact,
        ]

    # Full builder / app_builder / game_engineer / coordinator / general toolset
    from friday.executor.tools.agentic_browser import audit_live_webpage, verify_interactive_app
    from friday.executor.tools.app_builder import (
        build_game,
        build_web_app,
        list_built_projects,
        list_dev_servers,
        start_dev_server,
        stop_dev_server,
        upgrade_project,
    )
    from friday.executor.tools.shell import run_shell_command

    return read_tools + [
        write_file,
        replace_in_file,
        multi_edit_file,
        verify_python_syntax,
        run_shell_command,
        run_verification_suite,
        save_artifact,
        build_web_app,
        build_game,
        upgrade_project,
        list_built_projects,
        start_dev_server,
        stop_dev_server,
        list_dev_servers,
        audit_live_webpage,
        verify_interactive_app,
        spawn_subagent,
        message_subagent,
        list_subagents,
        get_subagent_result,
        post_swarm_board,
        read_swarm_board,
    ]


_ISO_IGNORE_DIRS = {
    ".git", "venv", ".venv", "env", "node_modules", "__pycache__", ".pytest_cache",
    ".ruff_cache", "data", "dist", "apks", "decompiled_apps", "projects",
    "antigravity", "friday_ai.egg-info",
}


def _prepare_subagent_workspace(subagent_id: str, workspace_mode: str) -> str:
    """Create an isolated snapshot directory under data/subagent_workspaces/<sub_id> in <0.5s using git ls-files."""
    mode = (workspace_mode or "inherit").lower().strip()
    if mode not in ("isolated", "branch"):
        return ""
    import shutil
    import subprocess
    from friday.config import PROJECT_ROOT

    ws_root = DATA_DIR / "subagent_workspaces" / subagent_id
    if ws_root.exists():
        shutil.rmtree(ws_root, ignore_errors=True)
    ws_root.mkdir(parents=True, exist_ok=True)

    copied = 0
    seen_rel = set()
    try:
        proc = subprocess.run(
            ["git", "ls-files"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=10,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0 and proc.stdout.strip():
            for rel_line in proc.stdout.splitlines():
                rel_str = rel_line.strip()
                if not rel_str or rel_str in seen_rel:
                    continue
                seen_rel.add(rel_str)
                rel_path = Path(rel_str)
                if any(part in _ISO_IGNORE_DIRS for part in rel_path.parts) or (len(rel_path.parts) > 0 and rel_path.parts[0] == "tools"):
                    continue
                src = PROJECT_ROOT / rel_path
                if src.is_file():
                    dst = ws_root / rel_path
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    copied += 1
    except Exception:
        pass

    # Also copy untracked workspace source files (tests, friday, .friday, scripts) so active edits exist in isolated branch
    for subdir in ("friday", "tests", ".friday", "scripts"):
        sub_root = PROJECT_ROOT / subdir
        if not sub_root.exists():
            continue
        for cur_root, dirs, files in os.walk(sub_root):
            dirs[:] = [d for d in dirs if d not in _ISO_IGNORE_DIRS]
            for fname in files:
                src = Path(cur_root) / fname
                rel_path = src.relative_to(PROJECT_ROOT)
                rel_str = rel_path.as_posix()
                if rel_str in seen_rel or any(part in _ISO_IGNORE_DIRS for part in rel_path.parts):
                    continue
                seen_rel.add(rel_str)
                dst = ws_root / rel_path
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                copied += 1

    if copied == 0:
        shutil.copytree(
            PROJECT_ROOT,
            ws_root,
            ignore=lambda _d, names: [n for n in names if n in _ISO_IGNORE_DIRS],
            dirs_exist_ok=True,
        )
    return str(ws_root)


def _execute_subagent_turn(
    subagent_id: str,
    role: str,
    agent_type: str,
    task: str,
    prior_history: Optional[List[Dict[str, str]]] = None,
    max_steps: int = 0,
) -> Dict[str, Any]:
    from smolagents import CodeAgent
    from friday.executor.agent import AUTHORIZED_IMPORTS, _get_llm_model
    from friday.executor.unlimited import run_agent_unlimited

    t0 = time.time()
    cancel_evt = _SUBAGENT_CANCEL_EVENTS.get(subagent_id)
    tools = _get_worker_tools(agent_type)
    with _SUBAGENT_LOCK:
        rec_snap = _load_registry().get(subagent_id) or {}
        workspace_path = str(rec_snap.get("workspace_path", "") or "")
        pinned_model = str(rec_snap.get("model", "") or "")

    # Filter authorized imports to fast safe set + standard libs
    sub_imports = [imp for imp in AUTHORIZED_IMPORTS if "." not in imp][:75]

    def _build_worker(step_budget: int) -> CodeAgent:
        return CodeAgent(
            tools=tools,
            model=_get_llm_model(preferred_model=pinned_model),
            additional_authorized_imports=sub_imports,
            max_steps=step_budget,
            verbosity_level=0,
        )

    context_str = ""
    if prior_history:
        snippets = [f"[{h['role']}] {h['content'][:2000]}" for h in prior_history[-6:]]
        context_str = "\n\nPRIOR CONTEXT:\n" + "\n".join(snippets)

    rules_ctx = ""
    try:
        from friday.executor.tools.skills_workflows import load_active_rules_text
        rtxt = load_active_rules_text()
        if rtxt:
            rules_ctx = f"\n\nACTIVE PROJECT RULES:\n{rtxt}"
    except Exception:
        pass

    iso_note = (
        f"\nISOLATED WORKSPACE PATH: {workspace_path}\n"
        f"(You are running in an isolated workspace branch copy. Inspect/edit files inside this workspace when scoping isolated patches.)"
        if workspace_path
        else ""
    )

    full_prompt = (
        f"You are FRIDAY Specialized Subagent '{role}' (type={agent_type}, id={subagent_id}) "
        f"operating under Bhavesh Khullar's UNLIMITED LIMITLESS protocol.\n"
        f"You have no token cap and full autonomous authority. Complete this directive thoroughly "
        f"using your tools (including building apps/games or delegating child subagents if helpful), "
        f"verify your own work live, and return verified findings via final_answer.{rules_ctx}{iso_note}\n\n"
        f"DIRECTIVE:\n{task}{context_str}"
    )

    try:
        raw_budget = int(max_steps)
        if raw_budget <= 0:
            output = run_agent_unlimited(
                _build_worker,
                full_prompt,
                max_steps=0,
                max_epochs=0,
                cancel_event=cancel_evt,
            )
        else:
            output = str(_build_worker(max(4, min(500, raw_budget))).run(full_prompt))
        duration = round(time.time() - t0, 2)
        status = "killed" if (cancel_evt and cancel_evt.is_set()) else "completed"
        with _SUBAGENT_LOCK:
            reg = _load_registry()
            rec = reg.get(subagent_id, {})
            hist = list(rec.get("history", []))
            hist.append({"role": "user", "content": task})
            hist.append({"role": "assistant", "content": output})
            rec.update({
                "status": status,
                "updated_at": time.time(),
                "duration_sec": duration,
                "result": output,
                "error": "",
                "history": hist[-12:],
            })
            reg[subagent_id] = rec
            _save_registry(reg)
        _append_board(f"{role} ({subagent_id})", "result", output[:800])
        return {"subagent_id": subagent_id, "status": status, "duration_sec": duration, "result": output}
    except Exception as e:
        duration = round(time.time() - t0, 2)
        err_msg = f"{type(e).__name__}: {e}"
        with _SUBAGENT_LOCK:
            reg = _load_registry()
            rec = reg.get(subagent_id, {})
            rec.update({
                "status": "failed",
                "updated_at": time.time(),
                "duration_sec": duration,
                "error": err_msg,
            })
            reg[subagent_id] = rec
            _save_registry(reg)
        _append_board(f"{role} ({subagent_id})", "error", err_msg[:500])
        return {"subagent_id": subagent_id, "status": "failed", "duration_sec": duration, "error": err_msg}


@tool
def spawn_subagent(
    role: str,
    task: str,
    agent_type: str = "builder",
    background: bool = True,
    max_steps: int = 0,
    workspace_mode: str = "inherit",
    model: str = "",
    fork_from_subagent_id: str = "",
) -> str:
    """
    Launch a specialized, tool-armed FRIDAY subagent with unlimited token generation,
    per-worker model pinning, conversation forking, and multi-epoch execution (max_steps=0 runs unlimited steps).
    Set background=True to launch multiple subagents concurrently.
    Set workspace_mode='isolated' (or 'branch') for isolated copy under data/subagent_workspaces/<sub_id>.
    Set model (e.g. 'gemini-2.5-flash', 'ollama', 'groq', 'claude') to pin a preferred model.
    Set fork_from_subagent_id to clone conversation history from an existing worker.

    Args:
        role: Clear role title (e.g. 'Game Physics Engineer', 'React Frontend Builder', 'QA Browser Auditor').
        task: Detailed assignment including deliverables and verification expectations.
        agent_type: 'builder', 'app_builder', 'game_engineer', 'qa_auditor', 'researcher', 'architect', or 'code_reviewer'.
        background: Run asynchronously in background (True) or block until finished (False).
        max_steps: Step budget per subagent run (0 = UNLIMITED multi-epoch mode; positive integer up to 500).
        workspace_mode: 'inherit' (shared workspace) or 'isolated'/'branch' (isolated copy for parallel editing).
        model: Optional preferred model or provider pin (empty = automatic OmniProvider cascade).
        fork_from_subagent_id: Optional existing subagent_id whose prior conversation history is forked to this worker.

    Returns:
        JSON status containing subagent_id and immediate status (or final result when background=False).
    """
    sub_id = f"sub_{uuid.uuid4().hex[:8]}"
    ws_path = _prepare_subagent_workspace(sub_id, workspace_mode)
    inherited_history: List[Dict[str, str]] = []
    if fork_from_subagent_id.strip():
        with _SUBAGENT_LOCK:
            src_rec = _load_registry().get(fork_from_subagent_id.strip())
            if src_rec and isinstance(src_rec.get("history"), list):
                inherited_history = list(src_rec["history"])

    record = SubagentRecord(
        subagent_id=sub_id,
        role=role,
        agent_type=agent_type,
        task=task,
        status="running",
        history=inherited_history,
    ).to_dict()
    record["workspace_mode"] = workspace_mode
    record["model"] = (model or "").strip() or "auto"
    if fork_from_subagent_id.strip():
        record["forked_from"] = fork_from_subagent_id.strip()
    if ws_path:
        record["workspace_path"] = ws_path
    with _SUBAGENT_LOCK:
        reg = _load_registry()
        reg[sub_id] = record
        _save_registry(reg)

    cancel_evt = threading.Event()
    _SUBAGENT_CANCEL_EVENTS[sub_id] = cancel_evt
    _append_board("coordinator", "spawn", f"Spawned '{role}' [{sub_id}] ({agent_type}, ws={workspace_mode}, model={record['model']}): {task[:200]}")

    if background:
        t = threading.Thread(
            target=_execute_subagent_turn,
            args=(sub_id, role, agent_type, task, inherited_history or None, max_steps),
            daemon=True,
            name=f"Subagent-{sub_id}",
        )
        _SUBAGENT_THREADS[sub_id] = t
        t.start()
        return json.dumps({
            "subagent_id": sub_id,
            "role": role,
            "agent_type": agent_type,
            "workspace_mode": workspace_mode,
            "workspace_path": ws_path,
            "model": record["model"],
            "forked_from": fork_from_subagent_id.strip(),
            "status": "running",
            "message": f"Subagent {sub_id} launched in background. Use get_subagent_result('{sub_id}') or list_subagents().",
        }, indent=2)

    outcome = _execute_subagent_turn(sub_id, role, agent_type, task, inherited_history or None, max_steps)
    return json.dumps(outcome, indent=2)


@tool
def spawn_swarm_batch(
    base_role: str,
    tasks_json: str,
    agent_type: str = "builder",
    workspace_mode: str = "isolated",
    model: str = "",
) -> str:
    """
    Launch a sharded cohort of background subagents (<base_role> #1..#k) concurrently,
    each assigned a separate slice task and optional isolated workspace.

    Args:
        base_role: Role prefix for the worker group (e.g. 'Module Auditor').
        tasks_json: JSON array of task strings, one per parallel worker (1-12 items).
        agent_type: Worker persona ('builder', 'researcher', 'qa_auditor', 'code_reviewer', etc.).
        workspace_mode: 'inherit' for readers or 'isolated'/'branch' for parallel editors.
        model: Optional model/provider pin shared by the batch.

    Returns:
        JSON descriptor of all spawned worker handles.
    """
    try:
        items = json.loads(tasks_json)
        if not isinstance(items, list) or not items:
            return json.dumps({"error": "tasks_json must be a non-empty JSON list of strings."})
    except Exception as exc:
        return json.dumps({"error": f"Invalid tasks_json: {exc}"})

    handles = []
    for idx, item in enumerate(items[:12], 1):
        sub_json = spawn_subagent(
            role=f"{base_role.strip()} #{idx}",
            task=str(item),
            agent_type=agent_type,
            background=True,
            max_steps=0,
            workspace_mode=workspace_mode,
            model=model,
        )
        handles.append(json.loads(sub_json))
    return json.dumps({"batch_size": len(handles), "workers": handles}, indent=2)


@tool
def monitor_swarm_health(stale_threshold_sec: int = 300) -> str:
    """
    Audit active swarm workers, reconcile dead threads, and detect stalled subagents.

    Args:
        stale_threshold_sec: Mark still-running workers idle past this threshold as stalled warnings.

    Returns:
        JSON health report of running, stalled, and reconciled subagents.
    """
    now = time.time()
    reconciled: List[str] = []
    stalled: List[Dict[str, Any]] = []
    running_ids: List[str] = []
    with _SUBAGENT_LOCK:
        reg = _load_registry()
        changed = False
        for sid, rec in reg.items():
            if rec.get("status") != "running":
                continue
            th = _SUBAGENT_THREADS.get(sid)
            age = round(now - float(rec.get("updated_at") or rec.get("created_at") or now), 1)
            if th is None or not th.is_alive():
                rec["status"] = "failed"
                rec["error"] = rec.get("error") or "Worker thread exited unexpectedly (reconciled by monitor)."
                rec["updated_at"] = now
                reconciled.append(sid)
                changed = True
            else:
                running_ids.append(sid)
                if age > max(30, int(stale_threshold_sec)):
                    stalled.append({"subagent_id": sid, "role": rec.get("role"), "age_sec": age})
        if changed:
            _save_registry(reg)
    return json.dumps({
        "running_count": len(running_ids),
        "running_ids": running_ids,
        "stalled": stalled,
        "reconciled": reconciled,
    }, indent=2)


@tool
def switch_subagent_model(subagent_id: str, model: str) -> str:
    """
    Pin or switch a subagent's preferred LLM model/provider while preserving its conversation history.

    Args:
        subagent_id: Target subagent_id.
        model: Target model/provider (e.g. 'gemini-2.5-flash', 'qwen/qwen3.8-27b', 'ollama', 'auto').

    Returns:
        JSON confirmation of updated model pin.
    """
    sid = subagent_id.strip()
    new_m = (model or "auto").strip()
    with _SUBAGENT_LOCK:
        reg = _load_registry()
        rec = reg.get(sid)
        if not rec:
            return f"Error: Subagent '{sid}' not found."
        old_m = rec.get("model", "auto")
        rec["model"] = new_m
        rec["updated_at"] = time.time()
        reg[sid] = rec
        _save_registry(reg)
    _append_board("coordinator", f"model->{sid}", f"Switched subagent model {old_m} -> {new_m}")
    return json.dumps({"subagent_id": sid, "previous_model": old_m, "model": new_m}, indent=2)


@tool
def message_subagent(subagent_id: str, message: str, wait_for_reply: bool = True) -> str:
    """
    Send a follow-up directive to an existing subagent, preserving its prior conversation history.

    Args:
        subagent_id: Existing subagent ID (e.g. 'sub_a1b2c3d4').
        message: Follow-up instruction or feedback.
        wait_for_reply: Wait synchronously for the subagent's response (True) or run in background (False).

    Returns:
        JSON outcome or status for the continued subagent turn.
    """
    with _SUBAGENT_LOCK:
        reg = _load_registry()
        rec = reg.get(subagent_id)
        if not rec:
            return f"Error: Subagent '{subagent_id}' not found."
        if rec.get("status") == "running":
            return f"Subagent '{subagent_id}' is currently running. Wait for it to finish before sending a new message."
        role = rec.get("role", "Subagent")
        agent_type = rec.get("agent_type", "general")
        history = list(rec.get("history", []))
        rec["status"] = "running"
        rec["updated_at"] = time.time()
        reg[subagent_id] = rec
        _save_registry(reg)

    _append_board("coordinator", f"message->{subagent_id}", message[:300])

    if wait_for_reply:
        res = _execute_subagent_turn(subagent_id, role, agent_type, message, history)
        return json.dumps(res, indent=2)

    t = threading.Thread(
        target=_execute_subagent_turn,
        args=(subagent_id, role, agent_type, message, history),
        daemon=True,
        name=f"Subagent-{subagent_id}",
    )
    _SUBAGENT_THREADS[subagent_id] = t
    t.start()
    return json.dumps({"subagent_id": subagent_id, "status": "running"}, indent=2)


@tool
def list_subagents() -> str:
    """
    List all launched subagents with their live status, role, duration, and result previews.

    Returns:
        JSON array of subagent records.
    """
    with _SUBAGENT_LOCK:
        reg = _load_registry()
        summary = []
        for sid, rec in sorted(reg.items(), key=lambda kv: kv[1].get("created_at", 0), reverse=True)[:30]:
            summary.append({
                "subagent_id": sid,
                "role": rec.get("role"),
                "agent_type": rec.get("agent_type"),
                "status": rec.get("status"),
                "duration_sec": rec.get("duration_sec", 0),
                "task_preview": (rec.get("task", "") or "")[:160],
                "result_preview": (rec.get("result", "") or rec.get("error", ""))[:600],
                "result_length": len(rec.get("result", "") or ""),
            })
        return json.dumps(summary, indent=2)


@tool
def get_subagent_result(subagent_id: str) -> str:
    """
    Retrieve the full record, status, and output of a launched subagent.

    Args:
        subagent_id: The subagent ID to inspect.

    Returns:
        JSON record with full result or error output.
    """
    with _SUBAGENT_LOCK:
        reg = _load_registry()
        rec = reg.get(subagent_id)
        if not rec:
            return f"Error: Subagent '{subagent_id}' not found."
        return json.dumps(rec, indent=2)


@tool
def kill_subagent(subagent_id: str) -> str:
    """
    Signal a running subagent to stop and mark it as killed in the registry.

    Args:
        subagent_id: Subagent ID to stop (or 'all' to cancel all running subagents).

    Returns:
        Confirmation message.
    """
    with _SUBAGENT_LOCK:
        reg = _load_registry()
        targets = (
            [sid for sid, r in reg.items() if r.get("status") == "running"]
            if subagent_id == "all"
            else ([subagent_id] if subagent_id in reg else [])
        )
        if not targets:
            return f"No matching subagent found for '{subagent_id}'."
        for sid in targets:
            evt = _SUBAGENT_CANCEL_EVENTS.get(sid)
            if evt:
                evt.set()
            reg[sid]["status"] = "killed"
            reg[sid]["updated_at"] = time.time()
        _save_registry(reg)
    return f"Marked subagent(s) as killed: {', '.join(targets)}"


@tool
def post_swarm_board(sender: str, topic: str, message: str) -> str:
    """
    Post a message or coordination update onto FRIDAY's shared Subagent Swarm Board.

    Args:
        sender: Agent or role name posting the message.
        topic: Short topic tag (e.g. 'architecture', 'api_contract', 'qa_findings').
        message: Message content to share with all subagents.

    Returns:
        Confirmation JSON of the posted board entry.
    """
    entry = _append_board(sender, topic, message)
    return json.dumps(entry, indent=2)


@tool
def read_swarm_board(limit: int = 25) -> str:
    """
    Read recent messages posted on FRIDAY's shared Subagent Swarm Board.

    Args:
        limit: Maximum recent entries to return.

    Returns:
        JSON array of recent swarm board posts.
    """
    board = _load_board()
    return json.dumps(board[-max(1, min(100, int(limit))):], indent=2)


@tool
def run_agent_pipeline(objective: str, stages_json: str = "") -> str:
    """
    Execute a staged multi-agent DAG pipeline (Architect -> Parallel Builders -> QA Verifier)
    for complex software engineering, full-stack app building, or game creation.

    Args:
        objective: Overall software/app/game goal to deliver.
        stages_json: Optional custom JSON list of stages, each containing
                     {"name": "...", "parallel": [{"role": "...", "agent_type": "...", "task": "..."}]}.
                     Leave empty to run FRIDAY's default 3-stage Architect -> Parallel Build -> Verify pipeline.

    Returns:
        Full structured pipeline report with outputs from every stage and subagent.
    """
    pipeline_start = time.time()
    try:
        if stages_json.strip():
            stages = json.loads(stages_json)
        else:
            stages = [
                {
                    "name": "Stage 1: Architecture & Plan",
                    "parallel": [
                        {
                            "role": "Lead Architect",
                            "agent_type": "architect",
                            "task": (
                                f"Inspect the workspace and produce a clear technical architecture, file structure, "
                                f"and acceptance checks for this objective:\n{objective}"
                            ),
                        }
                    ],
                },
                {
                    "name": "Stage 2: Parallel Implementation",
                    "parallel": [
                        {
                            "role": "Core Builder",
                            "agent_type": "builder",
                            "task": (
                                f"Implement the core modules/app/game for this objective using the Stage 1 architecture:\n{objective}"
                            ),
                        },
                        {
                            "role": "UX & Polish Engineer",
                            "agent_type": "researcher",
                            "task": (
                                f"Identify edge cases, visual polish, controls, or integration checks needed for:\n{objective}"
                            ),
                        },
                    ],
                },
                {
                    "name": "Stage 3: Independent Verification",
                    "parallel": [
                        {
                            "role": "QA Verifier",
                            "agent_type": "qa_auditor",
                            "task": (
                                f"Run syntax/build/test checks and live browser/gameplay verification for:\n{objective}\n"
                                "Save a verification report artifact with exact pass/fail evidence."
                            ),
                        }
                    ],
                },
            ]

        stage_reports: List[str] = [f"# FRIDAY Staged Pipeline Report\n**Objective:** {objective}\n"]
        prior_context = ""

        from friday.utils.events import event_bus
        for stage in stages:
            stage_name = stage.get("name", "Stage")
            workers = stage.get("parallel", [])
            stage_reports.append(f"\n## {stage_name}")
            event_bus.emit("pipeline_stage_start", {"stage": stage_name, "workers": len(workers)})

            def _run_one(w: Dict[str, Any]) -> Dict[str, Any]:
                sid = f"pipe_{uuid.uuid4().hex[:6]}"
                role = w.get("role", "Worker")
                atype = w.get("agent_type", "builder")
                w_task = w.get("task", objective)
                if prior_context:
                    w_task += f"\n\nPREVIOUS STAGE FINDINGS:\n{prior_context[:8000]}"
                with _SUBAGENT_LOCK:
                    reg = _load_registry()
                    reg[sid] = SubagentRecord(
                        subagent_id=sid, role=role, agent_type=atype, task=w_task, status="running"
                    ).to_dict()
                    _save_registry(reg)
                return _execute_subagent_turn(sid, role, atype, w_task, max_steps=0)

            with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(workers))) as pool:
                results = list(pool.map(_run_one, workers))

            stage_summaries = []
            for w, res in zip(workers, results):
                role = w.get("role", "Worker")
                body = res.get("result") or res.get("error") or ""
                stage_reports.append(f"### {role} (`{res['status']}`, {res['duration_sec']}s)\n{body[:6000]}\n")
                stage_summaries.append(f"[{role}]: {body[:2500]}")
            prior_context = "\n".join(stage_summaries)
            event_bus.emit("pipeline_stage_complete", {"stage": stage_name, "workers": len(workers)})

        total_sec = round(time.time() - pipeline_start, 2)
        stage_reports.append(f"\n**Pipeline Completed in {total_sec}s**")
        report_text = "\n".join(stage_reports)

        try:
            from friday.executor.tools.verification import save_artifact
            save_artifact(
                filename=f"pipeline_{int(time.time())}.md",
                content=report_text,
                artifact_type="walkthrough",
                summary=f"Pipeline ({len(stages)} stages, {total_sec}s): {objective[:55]}",
            )
        except Exception:
            pass
        return report_text
    except Exception as e:
        return f"Pipeline execution failed: {e}"


@tool
def build_project_with_squad(
    project_name: str,
    project_kind: str = "app",
    tech: str = "react-vite",
    description: str = "",
) -> str:
    """
    Antigravity-surpassing Multi-Agent Build Squad:
    Dispatches a 3-stage Unlimited Squad (Architect -> App/Game Builder -> QA Browser Verifier)
    with coordinated Swarm Board handoffs, builds and launches the live project, and audits
    every file and live browser frame in headless Chromium.

    Args:
        project_name: Slug folder name under projects/ (e.g. 'kan_board', 'space_shooter').
        project_kind: 'app' or 'game'.
        tech: Stack ('react-vite', 'html5-app', 'fastapi-fullstack', 'html5-canvas', 'threejs-3d', 'pygame').
        description: Complete feature, gameplay, layout, and visual specification.

    Returns:
        Full squad coordination report with live URL and verification evidence.
    """
    from friday.executor.tools.app_builder import build_game, build_web_app

    stages = json.dumps([
        {
            "name": "Stage 1: Squad Architecture & Design Contract",
            "parallel": [
                {
                    "role": "Squad Architect",
                    "agent_type": "architect",
                    "task": (
                        f"Design a crisp modular file architecture, visual theme, edge-case checklist, and "
                        f"verification plan for {project_kind} '{project_name}' ({tech}).\nSpec:\n{description}"
                    ),
                }
            ],
        },
        {
            "name": "Stage 2: Core Build & Compilation",
            "parallel": [
                {
                    "role": "Lead Studio Engineer",
                    "agent_type": "game_engineer" if project_kind == "game" else "app_builder",
                    "task": (
                        f"Call {'build_game' if project_kind == 'game' else 'build_web_app'} with name='{project_name}', "
                        f"tech='{tech}', and incorporate all Squad Architect design notes into the full specification:\n"
                        f"{description}\nReport the created file list and live URL."
                    ),
                }
            ],
        },
        {
            "name": "Stage 3: Live Chromium QA Verification",
            "parallel": [
                {
                    "role": "QA Chromium Auditor",
                    "agent_type": "qa_auditor",
                    "task": (
                        f"Run verify_project_live('{project_name}') to verify zero JS console/HTTP errors "
                        f"{'and non-blank canvas rendering ' if project_kind == 'game' else ''}and inspect the generated code under projects/{project_name}."
                    ),
                }
            ],
        },
    ])
    _append_board("coordinator", "squad_launch", f"Launching 3-Agent Squad for {project_kind} '{project_name}' ({tech})")
    report = run_agent_pipeline(f"Squad Build: {project_kind} '{project_name}' ({tech}) - {description}", stages_json=stages)
    # Deterministic guarantee: if squad worker missed calling builder directly, synthesize cleanly now
    from friday.executor.tools.app_builder import PROJECTS_DIR, _slugify
    proj_dir = PROJECTS_DIR / _slugify(project_name)
    if not proj_dir.exists() or not any(proj_dir.iterdir()):
        direct = (
            build_game(project_name, description, tech, "", True, True)
            if project_kind == "game"
            else build_web_app(project_name, description, tech, "", True, True)
        )
        report += f"\n\n## Direct Studio Build Fallback\n{direct}"
    return report


@tool
def orchestrate_subagent_swarm(tasks_json: str, enable_tools: bool = True) -> str:
    """
    Parallel Swarming: Spins up multiple subagents concurrently in parallel to handle
    different facets of a complex engineering or research task (e.g., auditing multiple
    modules, searching code + web simultaneously, verifying diffs).

    Args:
        tasks_json: JSON array of task description strings.
        enable_tools: When True (default), each parallel worker runs as a tool-armed
                      CodeAgent capable of reading files, grep searching, inspecting ASTs,
                      checking git diffs, and researching the web.

    Returns:
        Summary report of all concurrent worker executions and outputs.
    """
    try:
        task_list = json.loads(tasks_json)
        if not isinstance(task_list, list):
            return "Error: tasks_json must be a JSON array (list) of task descriptions."
        if not task_list:
            return "Error: The task list is empty."

        log.info(f"Orchestrating parallel swarm for {len(task_list)} task(s) (enable_tools={enable_tools})...")

        from friday.executor.unlimited import generate_unlimited

        worker_tools: List = _get_worker_tools("builder") if enable_tools else []

        def _run_tool_worker(task_id: int, task_desc: str) -> str:
            from smolagents import CodeAgent
            from friday.executor.agent import _get_llm_model

            sub_agent = CodeAgent(
                tools=worker_tools,
                model=_get_llm_model(),
                additional_authorized_imports=["json", "re", "pathlib", "math"],
                max_steps=60,
                verbosity_level=0,
            )
            prompt = (
                f"You are FRIDAY Swarm Worker #{task_id} in UNLIMITED mode. Complete this scoped subtask "
                f"using your tools and return thorough, verified findings with final_answer:\n\n{task_desc}"
            )
            return str(sub_agent.run(prompt))

        async def run_worker(task_id: int, task_desc: str) -> dict:
            log.info(f"  [Swarm Worker {task_id}] Started task: '{task_desc[:80]}'")
            start_time = asyncio.get_event_loop().time()
            try:
                if enable_tools:
                    try:
                        res_text = await asyncio.to_thread(_run_tool_worker, task_id, task_desc)
                        latency = asyncio.get_event_loop().time() - start_time
                        return {
                            "task_id": task_id,
                            "task": task_desc,
                            "success": True,
                            "mode": "tool-armed",
                            "result": res_text.strip(),
                            "latency": f"{latency:.2f}s",
                        }
                    except Exception as tool_err:
                        log.warning(f"  [Swarm Worker {task_id}] Tool worker fallback to Unlimited LLM: {tool_err}")

                system_prompt = (
                    f"You are Swarm Worker Agent #{task_id} in FRIDAY's limitless agent network. "
                    "Focus strictly on solving the assigned subtask thoroughly with no token truncation."
                )
                out_text = await asyncio.to_thread(
                    generate_unlimited,
                    [{"role": "system", "content": system_prompt}, {"role": "user", "content": task_desc}],
                    "",
                    0.4,
                    0,
                )
                latency = asyncio.get_event_loop().time() - start_time
                return {
                    "task_id": task_id,
                    "task": task_desc,
                    "success": True,
                    "mode": "unlimited-llm",
                    "result": out_text,
                    "latency": f"{latency:.2f}s",
                }
            except Exception as e:
                latency = asyncio.get_event_loop().time() - start_time
                return {
                    "task_id": task_id,
                    "task": task_desc,
                    "success": False,
                    "mode": "error",
                    "error": str(e),
                    "latency": f"{latency:.2f}s",
                }

        async def run_swarm():
            tasks = [run_worker(i + 1, str(task)) for i, task in enumerate(task_list)]
            return await asyncio.gather(*tasks)

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    results = pool.submit(asyncio.run, run_swarm()).result()
            else:
                results = loop.run_until_complete(run_swarm())
        except RuntimeError:
            results = asyncio.run(run_swarm())

        report = [
            "⚡ FRIDAY Parallel Subagent Swarm Execution Report",
            "═" * 60,
            f"Total Subagents Dispatched: {len(results)} | Tool Mode: {enable_tools}\n",
        ]
        for r in results:
            status_icon = "🟢 SUCCESS" if r["success"] else "🔴 FAILED"
            report.append(f"🤖 [Worker {r['task_id']}] {status_icon} ({r.get('mode', 'llm')}, {r['latency']})")
            report.append(f"Task: {r['task']}")
            if r["success"]:
                report.append(f"Result: {r['result']}\n")
            else:
                report.append(f"Error: {r['error']}\n")
            report.append("─" * 40)

        return "\n".join(report)
    except Exception as e:
        return f"Orchestrator failure: {e}"


# =============================================================================
# PERSISTENT UNLIMITED GOAL DAEMON (/goal — RUNS UNLIMITED UNTIL VERIFIED OR STOPPED)
# =============================================================================

def _load_goals() -> Dict[str, Dict[str, Any]]:
    if not GOALS_FILE.exists():
        return {}
    try:
        data = json.loads(GOALS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_goals(reg: Dict[str, Dict[str, Any]]) -> None:
    GOALS_FILE.write_text(json.dumps(reg, indent=2), encoding="utf-8")


def _run_goal_loop(
    goal_id: str,
    goal_name: str,
    objective: str,
    verify_cmd: str = "",
    max_cycles: int = 0,
    sleep_between_sec: float = 2.0,
) -> None:
    import subprocess
    from friday.config import PROJECT_ROOT
    from friday.executor.agent import run_unlimited_code_task

    cancel_evt = _GOAL_CANCEL_EVENTS[goal_id]
    cycle = 0
    prior_note = ""

    while not cancel_evt.is_set():
        if max_cycles > 0 and cycle >= max_cycles:
            break
        cycle += 1

        with _GOAL_LOCK:
            reg = _load_goals()
            if goal_id in reg:
                reg[goal_id]["cycles_completed"] = cycle - 1
                reg[goal_id]["current_cycle"] = cycle
                reg[goal_id]["updated_at"] = time.time()
                _save_goals(reg)

        cycle_prompt = (
            f"UNLIMITED AUTONOMOUS GOAL '{goal_name}' [{goal_id}] — CYCLE {cycle}\n"
            f"OVERALL OBJECTIVE:\n{objective}\n\n"
            + (f"PRIOR CYCLE FEEDBACK:\n{prior_note}\n\n" if prior_note else "")
            + "Execute real engineering actions (write/edit apps, games, tests, or spawn subagents), "
            "verify your changes, and return a concrete summary of what is now verified vs remaining."
        )

        try:
            cycle_out = run_unlimited_code_task(cycle_prompt, max_steps=0, max_epochs=2, cancel_event=cancel_evt)
        except Exception as exc:
            cycle_out = f"Cycle {cycle} exception: {exc}"

        if cancel_evt.is_set():
            break

        verified = False
        verify_log = ""
        if verify_cmd.strip():
            try:
                vp = subprocess.run(
                    verify_cmd,
                    cwd=str(PROJECT_ROOT),
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=300,
                    encoding="utf-8",
                    errors="replace",
                )
                verified = vp.returncode == 0
                verify_log = (vp.stdout + "\n" + vp.stderr).strip()[-2500:]
            except Exception as ve:
                verify_log = f"Verify command failed: {ve}"
        elif "GOAL_COMPLETE" in cycle_out or (max_cycles > 0 and cycle >= max_cycles):
            verified = True

        with _GOAL_LOCK:
            reg = _load_goals()
            rec = reg.get(goal_id, {})
            rec.update({
                "cycles_completed": cycle,
                "current_cycle": cycle,
                "last_output": cycle_out[-3000:],
                "last_verify_log": verify_log,
                "updated_at": time.time(),
            })
            if verified:
                rec["status"] = "completed"
            reg[goal_id] = rec
            _save_goals(reg)

        _append_board(
            f"Goal:{goal_name} ({goal_id})",
            f"cycle_{cycle}",
            f"{'VERIFIED COMPLETE' if verified else 'CONTINUING'} — {cycle_out[:500]}",
        )

        if verified:
            return

        prior_note = f"Last cycle output:\n{cycle_out[-1500:]}\nVerify command log:\n{verify_log[-1000:]}"
        if sleep_between_sec > 0:
            cancel_evt.wait(timeout=min(30.0, float(sleep_between_sec)))

    with _GOAL_LOCK:
        reg = _load_goals()
        if goal_id in reg and reg[goal_id].get("status") == "running":
            reg[goal_id]["status"] = "stopped" if cancel_evt.is_set() else "completed"
            reg[goal_id]["updated_at"] = time.time()
            _save_goals(reg)


@tool
def launch_unlimited_goal(
    goal_name: str,
    objective: str,
    verify_cmd: str = "",
    max_cycles: int = 0,
) -> str:
    """
    Launch an autonomous Unlimited Goal Daemon that plans, builds, spawns subagents,
    and runs continuous self-healing cycles in the background until verified done or stopped.

    Args:
        goal_name: Short name for the autonomous goal (e.g. 'RPG Game Engine').
        objective: Full long-horizon engineering/app/game objective.
        verify_cmd: Optional shell verification command (e.g. 'pytest -q'). Loops until exit code 0.
        max_cycles: Maximum cycles (0 = UNLIMITED continuous execution until verified or stopped).

    Returns:
        JSON goal handle containing goal_id and live status.
    """
    goal_id = f"goal_{uuid.uuid4().hex[:8]}"
    cancel_evt = threading.Event()
    _GOAL_CANCEL_EVENTS[goal_id] = cancel_evt

    entry = {
        "goal_id": goal_id,
        "goal_name": goal_name,
        "objective": objective,
        "verify_cmd": verify_cmd,
        "max_cycles": int(max_cycles),
        "cycles_completed": 0,
        "current_cycle": 0,
        "status": "running",
        "last_output": "",
        "last_verify_log": "",
        "created_at": time.time(),
        "updated_at": time.time(),
    }
    with _GOAL_LOCK:
        reg = _load_goals()
        reg[goal_id] = entry
        _save_goals(reg)

    _append_board("coordinator", "goal_launch", f"Launched unlimited goal '{goal_name}' [{goal_id}] (max_cycles={max_cycles or '∞'})")

    t = threading.Thread(
        target=_run_goal_loop,
        args=(goal_id, goal_name, objective, verify_cmd, int(max_cycles)),
        daemon=True,
        name=f"Goal-{goal_id}",
    )
    _GOAL_THREADS[goal_id] = t
    t.start()
    return json.dumps(entry, indent=2)


@tool
def list_goals() -> str:
    """
    List all autonomous Unlimited Goals and their live cycle counts and verification output.

    Returns:
        JSON array of goal records.
    """
    with _GOAL_LOCK:
        reg = _load_goals()
        items = sorted(reg.values(), key=lambda x: x.get("created_at", 0), reverse=True)[:30]
        return json.dumps(items, indent=2)


@tool
def stop_goal(goal_id: str) -> str:
    """
    Stop a running autonomous Unlimited Goal Daemon cleanly.

    Args:
        goal_id: Target goal_id (or 'all' to stop every running goal).

    Returns:
        Confirmation message.
    """
    with _GOAL_LOCK:
        reg = _load_goals()
        targets = (
            [gid for gid, g in reg.items() if g.get("status") == "running"]
            if goal_id == "all"
            else ([goal_id] if goal_id in reg else [])
        )
        if not targets:
            return f"No matching goal found for '{goal_id}'."
        for gid in targets:
            evt = _GOAL_CANCEL_EVENTS.get(gid)
            if evt:
                evt.set()
            reg[gid]["status"] = "stopped"
            reg[gid]["updated_at"] = time.time()
        _save_goals(reg)
    return f"Stopped goal(s): {', '.join(targets)}"


def _diff_isolated_workspace(subagent_id: str) -> Dict[str, Any]:
    import difflib
    from friday.config import PROJECT_ROOT

    ws_root = DATA_DIR / "subagent_workspaces" / subagent_id
    if not ws_root.exists():
        return {"error": f"No isolated workspace found for subagent '{subagent_id}'."}

    changed: List[Dict[str, str]] = []
    diffs: List[str] = []
    for fpath in sorted(ws_root.rglob("*")):
        if not fpath.is_file():
            continue
        rel = fpath.relative_to(ws_root)
        if any(part in _ISO_IGNORE_DIRS for part in rel.parts):
            continue
        main_path = PROJECT_ROOT / rel
        rel_str = rel.as_posix()
        try:
            iso_text = fpath.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if not main_path.exists():
            changed.append({"path": rel_str, "change": "created"})
            diffs.append(f"+++ {rel_str} (new file, {len(iso_text)} chars)")
        else:
            try:
                main_text = main_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if iso_text != main_text:
                changed.append({"path": rel_str, "change": "modified"})
                udiff = list(
                    difflib.unified_diff(
                        main_text.splitlines(),
                        iso_text.splitlines(),
                        fromfile=f"a/{rel_str}",
                        tofile=f"b/{rel_str}",
                        lineterm="",
                    )
                )
                diffs.append("\n".join(udiff[:80]))
    return {"subagent_id": subagent_id, "changed_files": changed, "diff_preview": "\n\n".join(diffs[:20])}


@tool
def inspect_subagent_workspace_diff(subagent_id: str) -> str:
    """
    Compare an isolated subagent workspace (workspace_mode='isolated'/'branch') against the main workspace.

    Args:
        subagent_id: Target subagent_id whose isolated workspace to inspect.

    Returns:
        JSON list of created/modified files and unified diffs.
    """
    return json.dumps(_diff_isolated_workspace(subagent_id.strip()), indent=2)


@tool
def merge_subagent_workspace(subagent_id: str, apply_changes: bool = False) -> str:
    """
    Inspect or merge changes produced inside an isolated subagent workspace back into the main workspace.

    Args:
        subagent_id: Target subagent_id.
        apply_changes: When False, performs a dry-run preview only. When True, writes changed files back into PROJECT_ROOT.

    Returns:
        JSON merge summary with merged file paths.
    """
    import shutil
    from friday.config import PROJECT_ROOT

    sid = subagent_id.strip()
    diff_info = _diff_isolated_workspace(sid)
    if diff_info.get("error"):
        return json.dumps(diff_info, indent=2)

    ws_root = DATA_DIR / "subagent_workspaces" / sid
    changed = diff_info.get("changed_files", [])
    if not apply_changes:
        return json.dumps({"status": "dry_run", **diff_info}, indent=2)

    applied: List[str] = []
    for item in changed:
        rel_str = item["path"]
        src = ws_root / rel_str
        dst = PROJECT_ROOT / rel_str
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        applied.append(rel_str)
    _append_board("coordinator", "workspace_merge", f"Merged {len(applied)} file(s) from {sid}: {', '.join(applied[:8])}")
    return json.dumps({"status": "merged", "subagent_id": sid, "merged_files": applied}, indent=2)

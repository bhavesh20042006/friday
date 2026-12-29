"""
FRIDAY Programmable Python Workflow DSL Engine (Antigravity `run_workflow` parity+).

Allows writing Python workflow scripts that orchestrate FRIDAY's agents, tools,
parallel thread fan-outs, sequential stages, shared swarm board, and artifacts
with live progress streamed over EventBus.

Primitives injected directly into workflow scripts:
  - args: dict
  - phase(name): context manager emitting workflow_phase telemetry
  - parallel(fn, items, max_workers=6): execute callable in parallel across items
  - pipeline(*stages, initial=None): chain sequential transforms
  - call_tool(tool_name, **kwargs): execute any FRIDAY SmolAgent tool directly
  - agent(role, task, agent_type='builder', max_steps=0): run Unlimited Subagent
  - llm(prompt, system='...'): generate via FRIDAY Unlimited Engine
  - board_post(sender, topic, message) / board_read(limit=20)
  - save_artifact(filename, content, artifact_type='walkthrough', summary='')
  - output(value) / result: store structured return value
"""

from __future__ import annotations

import concurrent.futures
import contextlib
import json
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List

from smolagents import tool

from friday.config import DATA_DIR
from friday.executor.hooks import run_hooks
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("workflows_dsl")

WORKFLOWS_DIR = DATA_DIR / "workflows"
WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
WORKFLOW_RUNS_FILE = WORKFLOWS_DIR / "runs.json"
_WF_LOCK = threading.Lock()


def _load_runs() -> List[Dict[str, Any]]:
    if not WORKFLOW_RUNS_FILE.exists():
        return []
    try:
        data = json.loads(WORKFLOW_RUNS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _record_run(entry: Dict[str, Any]) -> None:
    with _WF_LOCK:
        runs = _load_runs()
        runs.insert(0, entry)
        WORKFLOW_RUNS_FILE.write_text(json.dumps(runs[:50], indent=2, default=str), encoding="utf-8")


@tool
def run_workflow_script(script: str, description: str = "Custom FRIDAY Workflow", args_json: str = "{}") -> str:
    """
    Execute a programmable Python workflow script with built-in multi-agent and tool orchestration primitives:
    `args`, `phase(name)`, `parallel(fn, items, max_workers=6)`, `pipeline(*steps, initial=None)`,
    `call_tool(tool_name, **kwargs)`, `agent(role, task, agent_type='builder')`, `llm(prompt, system='')`,
    `board_post(sender, topic, message)`, `board_read(limit=20)`, and `save_artifact(...)`.
    Set `result = ...` (or call `output(val)`) inside the script to return structured output.

    Args:
        script: Valid Python workflow orchestration script using injected primitives.
        description: Short summary of the workflow objective.
        args_json: Optional JSON object passed into the workflow as `args`.

    Returns:
        JSON execution report containing workflow_id, phase timings, duration, and returned result.
    """
    wf_id = f"wf_{uuid.uuid4().hex[:8]}"
    t0 = time.time()
    try:
        parsed_args = json.loads(args_json) if args_json.strip() else {}
        if not isinstance(parsed_args, dict):
            parsed_args = {"value": parsed_args}
    except Exception as exc:
        return json.dumps({"workflow_id": wf_id, "status": "error", "error": f"Invalid args_json: {exc}"}, indent=2)

    run_hooks("on_workflow", {"workflow_id": wf_id, "description": description, "status": "start"})
    event_bus.emit("workflow_start", {"workflow_id": wf_id, "description": description})

    phase_log: List[Dict[str, Any]] = []
    captured_logs: List[str] = []
    output_holder: Dict[str, Any] = {"value": None}

    @contextlib.contextmanager
    def phase(name: str):
        p0 = time.time()
        event_bus.emit("workflow_phase_start", {"workflow_id": wf_id, "phase": name})
        try:
            yield
            dur = round(time.time() - p0, 3)
            phase_log.append({"phase": name, "status": "done", "duration_sec": dur})
            event_bus.emit("workflow_phase_done", {"workflow_id": wf_id, "phase": name, "duration_sec": dur})
        except Exception as exc:
            dur = round(time.time() - p0, 3)
            phase_log.append({"phase": name, "status": "error", "duration_sec": dur, "error": str(exc)})
            raise

    def parallel(fn: Callable[[Any], Any], items: Iterable[Any], max_workers: int = 6) -> List[Any]:
        item_list = list(items)
        if not item_list:
            return []
        workers = max(1, min(16, int(max_workers), len(item_list)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            return list(pool.map(fn, item_list))

    def pipeline(*fns: Callable[[Any], Any], initial: Any = None) -> Any:
        val = initial
        for fn in fns:
            val = fn(val)
        return val

    def _build_tool_map() -> Dict[str, Any]:
        from friday.executor.agent import _get_tools
        return {getattr(t, "name", str(t)): t for t in _get_tools()}

    _tool_map_cache: Dict[str, Any] | None = None

    def call_tool(tool_name: str, **kwargs: Any) -> Any:
        nonlocal _tool_map_cache
        if _tool_map_cache is None:
            _tool_map_cache = _build_tool_map()
        t_obj = _tool_map_cache.get(tool_name)
        if t_obj is None:
            raise KeyError(f"Unknown FRIDAY tool '{tool_name}'")
        event_bus.emit("workflow_call_tool", {"workflow_id": wf_id, "tool": tool_name})
        return t_obj(**kwargs)

    def agent(role: str, task: str, agent_type: str = "builder", max_steps: int = 0) -> Dict[str, Any]:
        from friday.executor.tools.orchestrator import spawn_subagent
        raw = spawn_subagent(role=role, task=task, agent_type=agent_type, background=False, max_steps=max_steps)
        try:
            return json.loads(raw)
        except Exception:
            return {"raw": raw}

    def llm(prompt: str, system: str = "You are F.R.I.D.A.Y. autonomous engineering brain.", temperature: float = 0.35) -> str:
        from friday.executor.unlimited import generate_unlimited
        return generate_unlimited(
            [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            temperature=temperature,
            max_chunks=0,
        )

    def board_post(sender: str, topic: str, message: str) -> str:
        from friday.executor.tools.orchestrator import post_swarm_board
        return post_swarm_board(sender=sender, topic=topic, message=message)

    def board_read(limit: int = 20) -> List[Dict[str, Any]]:
        from friday.executor.tools.orchestrator import read_swarm_board
        return json.loads(read_swarm_board(limit=limit))

    def save_wf_artifact(filename: str, content: str, artifact_type: str = "walkthrough", summary: str = "") -> str:
        from friday.executor.tools.verification import save_artifact
        return save_artifact(filename=filename, content=content, artifact_type=artifact_type, summary=summary)

    def log_msg(*parts: Any) -> None:
        captured_logs.append(" ".join(str(p) for p in parts))

    def output(val: Any) -> Any:
        output_holder["value"] = val
        return val

    env_ns: Dict[str, Any] = {
        "__name__": "__friday_workflow__",
        "args": parsed_args,
        "phase": phase,
        "parallel": parallel,
        "pipeline": pipeline,
        "call_tool": call_tool,
        "agent": agent,
        "llm": llm,
        "board_post": board_post,
        "board_read": board_read,
        "save_artifact": save_wf_artifact,
        "log": log_msg,
        "print": log_msg,
        "output": output,
        "result": None,
        "json": json,
        "time": time,
    }

    try:
        compiled = compile(script, f"<workflow:{wf_id}>", "exec")
        exec(compiled, env_ns, env_ns)
        final_res = output_holder["value"] if output_holder["value"] is not None else env_ns.get("result")
        duration = round(time.time() - t0, 3)
        report = {
            "workflow_id": wf_id,
            "description": description,
            "status": "completed",
            "duration_sec": duration,
            "phases": phase_log,
            "logs": captured_logs[-50:],
            "result": final_res,
        }
        _record_run(report)
        event_bus.emit("workflow_complete", {"workflow_id": wf_id, "duration_sec": duration, "phases": len(phase_log)})
        run_hooks("on_workflow", {"workflow_id": wf_id, "description": description, "status": "completed", "duration_sec": duration})
        return json.dumps(report, indent=2, default=str)
    except Exception as exc:
        duration = round(time.time() - t0, 3)
        report = {
            "workflow_id": wf_id,
            "description": description,
            "status": "failed",
            "duration_sec": duration,
            "phases": phase_log,
            "logs": captured_logs[-50:],
            "error": f"{type(exc).__name__}: {exc}",
        }
        _record_run(report)
        event_bus.emit("workflow_error", {"workflow_id": wf_id, "error": str(exc)[:200]})
        return json.dumps(report, indent=2, default=str)


@tool
def list_workflow_runs() -> str:
    """
    List recent programmable Python workflow script runs with phase timings and outputs.

    Returns:
        JSON array of workflow run records.
    """
    with _WF_LOCK:
        return json.dumps(_load_runs(), indent=2)

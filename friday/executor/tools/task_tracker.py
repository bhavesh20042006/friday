"""
FRIDAY Live Task Checklist, Focus Tracker & Structured Clarification Protocol.

Mirrors and surpasses Antigravity's update_steps, update_focus, and ask_question:
  - Thread-safe live state persisted to data/task_state.json
  - Streams task_focus, task_steps, and operator_question events via EventBus SSE
  - Cockpit renders the live checklist and focus banner cleanly in real time
"""

from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List

from smolagents import tool

from friday.config import DATA_DIR
from friday.utils.events import event_bus

STATE_FILE = DATA_DIR / "task_state.json"
_LOCK = threading.Lock()
_DEFAULT_STATE: Dict[str, Any] = {
    "focus": "Ready for Operator Directive",
    "steps": [],
    "pending_question": None,
    "updated_at": 0.0,
}


def get_task_state() -> Dict[str, Any]:
    with _LOCK:
        if not STATE_FILE.exists():
            return dict(_DEFAULT_STATE)
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {**_DEFAULT_STATE, **data}
        except Exception:
            pass
        return dict(_DEFAULT_STATE)


def _save_state(state: Dict[str, Any]) -> Dict[str, Any]:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = time.time()
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return state


@tool
def set_agent_focus(focus: str) -> str:
    """
    Update FRIDAY's live status focus summary shown in the Cockpit header during multi-step work.

    Args:
        focus: Concise present-participle phrase (3-8 words), e.g. 'Running static AST diagnostics'.

    Returns:
        Confirmation JSON of the updated focus state.
    """
    with _LOCK:
        st = get_task_state() if False else (
            json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else dict(_DEFAULT_STATE)
        )
        st["focus"] = str(focus or "").strip()[:140] or "Autonomous execution"
        _save_state(st)
    event_bus.emit("task_focus", {"focus": st["focus"]})
    return json.dumps({"focus": st["focus"], "updated_at": st["updated_at"]})


@tool
def update_task_steps(steps_json: str) -> str:
    """
    Publish or update an ordered execution checklist in FRIDAY's Cockpit UI.

    Args:
        steps_json: JSON array of step objects: [{"title": "...", "status": "pending|in_progress|done|skipped|failed"}].

    Returns:
        JSON checklist summary.
    """
    try:
        steps = json.loads(steps_json)
        if not isinstance(steps, list):
            return "Error: steps_json must be a JSON array."
    except Exception as exc:
        return f"Error parsing steps_json: {exc}"

    allowed = {"pending", "in_progress", "done", "skipped", "failed"}
    normalized: List[Dict[str, str]] = []
    for item in steps[:12]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        status = str(item.get("status", "pending")).lower().strip()
        if status not in allowed:
            status = "pending"
        normalized.append({"title": title[:120], "status": status})

    with _LOCK:
        st = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else dict(_DEFAULT_STATE)
        st["steps"] = normalized
        _save_state(st)

    event_bus.emit("task_steps", {"steps": normalized, "count": len(normalized)})
    return json.dumps({"steps": normalized, "count": len(normalized)}, indent=2)


def record_operator_question(question: str, options: List[str]) -> Dict[str, Any]:
    q_obj = {
        "id": f"q_{uuid.uuid4().hex[:8]}",
        "question": question.strip(),
        "options": [str(o).strip() for o in options if str(o).strip()][:8],
        "answer": None,
        "created_at": time.time(),
    }
    with _LOCK:
        st = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else dict(_DEFAULT_STATE)
        st["pending_question"] = q_obj
        _save_state(st)
    event_bus.emit("operator_question", q_obj)
    return q_obj


def answer_operator_question(question_id: str, answer: str) -> Dict[str, Any]:
    with _LOCK:
        st = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else dict(_DEFAULT_STATE)
        pq = st.get("pending_question")
        if pq and (not question_id or pq.get("id") == question_id):
            pq["answer"] = answer.strip()
            pq["answered_at"] = time.time()
            st["pending_question"] = pq
            _save_state(st)
            event_bus.emit("operator_question_answered", {"id": pq["id"], "answer": pq["answer"]})
            return pq
    return {"error": "No matching pending question."}


@tool
def ask_operator_question(question: str, options_json: str = "[]") -> str:
    """
    Present a structured multiple-choice clarification card to the operator in FRIDAY's Cockpit UI.

    Args:
        question: Clear clarifying question to display.
        options_json: JSON array of option strings (e.g. '["(Recommended) React+Vite", "FastAPI Full-Stack"]').

    Returns:
        JSON descriptor of the posted clarification card.
    """
    try:
        opts = json.loads(options_json) if options_json.strip() else []
        if not isinstance(opts, list):
            opts = [str(opts)]
    except Exception:
        opts = []
    q_obj = record_operator_question(question, [str(x) for x in opts])
    return json.dumps(q_obj, indent=2)

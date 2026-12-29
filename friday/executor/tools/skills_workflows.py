"""
FRIDAY Project Rules, Custom Skills & Autonomous Scheduled Automations Engine.

Mirrors and surpasses Antigravity W11 (Project Rules), W12 (Skills), and W15 (Automations):
  - Hierarchical discovery across .friday/rules/*.md, .agents/rules/*.md, AGENTS.md, and GEMINI.md
  - Custom skills discovery across .friday/skills/*/SKILL.md and .agents/skills/*/SKILL.md
  - Persistent background interval AND 5-field cron Automations with auto-resume on server boot
"""

from __future__ import annotations

import json
import re
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from smolagents import tool

from friday.config import DATA_DIR, PROJECT_ROOT
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("skills_workflows")

RULES_DIR = PROJECT_ROOT / ".friday" / "rules"
SKILLS_DIR = PROJECT_ROOT / ".friday" / "skills"
ALT_RULES_DIRS = [PROJECT_ROOT / ".agents" / "rules", PROJECT_ROOT / ".agent" / "rules"]
ALT_SKILLS_DIRS = [PROJECT_ROOT / ".agents" / "skills", PROJECT_ROOT / ".agent" / "skills"]
ROOT_RULE_FILES = [PROJECT_ROOT / "AGENTS.md", PROJECT_ROOT / "GEMINI.md"]
AUTO_DIR = DATA_DIR / "automations"
AUTO_FILE = AUTO_DIR / "registry.json"

for _d in (RULES_DIR, SKILLS_DIR, AUTO_DIR):
    _d.mkdir(parents=True, exist_ok=True)

_AUTO_LOCK = threading.Lock()
_AUTO_THREADS: Dict[str, threading.Thread] = {}
_AUTO_STOP_EVENTS: Dict[str, threading.Event] = {}


def _safe_slug(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", (name or "item").strip()).strip("_").lower()
    return s or f"item_{int(time.time())}"


def load_active_rules_text(max_chars: int = 6000) -> str:
    """Return deduplicated markdown content of active rules across .friday/rules, .agents/rules, AGENTS.md, and GEMINI.md."""
    parts: List[str] = []
    seen_paths = set()
    candidates: List[Path] = []
    for root_file in ROOT_RULE_FILES:
        if root_file.exists():
            candidates.append(root_file)
    for rdir in [RULES_DIR, *ALT_RULES_DIRS]:
        if rdir.exists():
            candidates.extend(sorted(rdir.glob("*.md")))

    for p in candidates:
        try:
            resolved = str(p.resolve())
            if resolved in seen_paths:
                continue
            seen_paths.add(resolved)
            txt = p.read_text(encoding="utf-8", errors="replace").strip()
            if txt:
                rel = p.relative_to(PROJECT_ROOT).as_posix() if p.is_relative_to(PROJECT_ROOT) else p.name
                parts.append(f"[Rule: {rel}]\n{txt}")
        except Exception:
            pass
    joined = "\n\n".join(parts)
    return joined[:max_chars] if len(joined) > max_chars else joined


@tool
def create_project_rule(rule_name: str, instructions: str) -> str:
    """
    Create or update a persistent FRIDAY Project Rule under .friday/rules/<rule_name>.md.
    Active rules are automatically respected by FRIDAY's App/Game Studio and subagents.

    Args:
        rule_name: Short identifier (e.g. 'typescript_strict', 'dark_ui_standard').
        instructions: Markdown rule instructions to enforce across tasks.

    Returns:
        Confirmation with path to the saved rule file.
    """
    slug = _safe_slug(rule_name)
    path = RULES_DIR / f"{slug}.md"
    content = f"# Rule: {slug}\nUpdated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n{instructions.strip()}\n"
    path.write_text(content, encoding="utf-8")
    event_bus.emit("rule_saved", {"rule": slug, "path": str(path)})
    return f"Saved project rule '.friday/rules/{slug}.md' ({len(content)} chars)."


@tool
def list_project_rules() -> str:
    """
    List all active FRIDAY & Antigravity-compatible rules (.friday/rules/*.md, .agents/rules/*.md, AGENTS.md, GEMINI.md).

    Returns:
        JSON array of rule files and previews.
    """
    items = []
    seen = set()
    candidates: List[Path] = [rf for rf in ROOT_RULE_FILES if rf.exists()]
    for rdir in [RULES_DIR, *ALT_RULES_DIRS]:
        if rdir.exists():
            candidates.extend(sorted(rdir.glob("*.md")))
    for p in candidates:
        res = str(p.resolve())
        if res in seen:
            continue
        seen.add(res)
        txt = p.read_text(encoding="utf-8", errors="replace")
        rel = p.relative_to(PROJECT_ROOT).as_posix() if p.is_relative_to(PROJECT_ROOT) else p.name
        items.append({"name": p.stem, "filename": p.name, "path": rel, "preview": txt[:300], "content": txt})
    return json.dumps(items, indent=2)


@tool
def create_skill(skill_name: str, description: str, workflow_steps: str) -> str:
    """
    Package a reusable FRIDAY Skill (.friday/skills/<skill_name>/SKILL.md).

    Args:
        skill_name: Skill slug (e.g. 'threejs_arcade_game', 'fastapi_crud_service').
        description: When and why to apply this skill.
        workflow_steps: Markdown instructions, checklist, and verification steps.

    Returns:
        Confirmation with path to the created SKILL.md.
    """
    slug = _safe_slug(skill_name)
    sdir = SKILLS_DIR / slug
    sdir.mkdir(parents=True, exist_ok=True)
    path = sdir / "SKILL.md"
    content = (
        f"---\nname: {slug}\ndescription: {description.strip()}\n---\n\n"
        f"# {slug}\n\n{workflow_steps.strip()}\n"
    )
    path.write_text(content, encoding="utf-8")
    event_bus.emit("skill_saved", {"skill": slug, "path": str(path)})
    return f"Created skill '.friday/skills/{slug}/SKILL.md'."


@tool
def list_skills() -> str:
    """
    List all custom reusable skills registered under .friday/skills/ and .agents/skills/.

    Returns:
        JSON array of custom skills and their instructions.
    """
    items = []
    seen = set()
    for sdir in [SKILLS_DIR, *ALT_SKILLS_DIRS]:
        if sdir.exists():
            for p in sorted(sdir.glob("*/SKILL.md")):
                res = str(p.resolve())
                if res in seen:
                    continue
                seen.add(res)
                txt = p.read_text(encoding="utf-8", errors="replace")
                rel = str(p.relative_to(PROJECT_ROOT)) if p.is_relative_to(PROJECT_ROOT) else str(p)
                items.append({"name": p.parent.name, "path": rel, "content": txt})
    return json.dumps(items, indent=2)


def _parse_cron_field(field_str: str, min_val: int, max_val: int) -> set[int]:
    """Parse one standard 5-field cron token (supports *, */step, a-b, a-b/step, comma lists)."""
    vals: set[int] = set()
    for part in field_str.split(","):
        part = part.strip()
        if not part:
            continue
        step = 1
        if "/" in part:
            base, step_s = part.split("/", 1)
            step = max(1, int(step_s))
        else:
            base = part
        if base == "*":
            lo, hi = min_val, max_val
        elif "-" in base:
            lo_s, hi_s = base.split("-", 1)
            lo, hi = max(min_val, int(lo_s)), min(max_val, int(hi_s))
        else:
            v = int(base)
            if min_val <= v <= max_val:
                vals.add(v)
            continue
        vals.update(range(lo, hi + 1, step))
    return vals


def _compute_next_cron_delay(cron_expr: str) -> float:
    """Return seconds until next minute matching a 5-field cron expression ('m h dom mon dow')."""
    fields = (cron_expr or "").split()
    if len(fields) != 5:
        raise ValueError(f"Cron expression must have 5 space-separated fields, got: '{cron_expr}'")
    minutes = _parse_cron_field(fields[0], 0, 59)
    hours = _parse_cron_field(fields[1], 0, 23)
    doms = _parse_cron_field(fields[2], 1, 31)
    months = _parse_cron_field(fields[3], 1, 12)
    dows = _parse_cron_field(fields[4], 0, 7)
    if 7 in dows:
        dows.add(0)

    now = time.time()
    candidate = int(now // 60) * 60 + 60
    # Scan up to 7 days (10080 minutes)
    for _ in range(10080):
        dt = datetime.fromtimestamp(candidate)
        cron_dow = (dt.weekday() + 1) % 7  # Sun=0..Sat=6
        if (
            dt.minute in minutes
            and dt.hour in hours
            and dt.day in doms
            and dt.month in months
            and cron_dow in dows
        ):
            return max(10.0, float(candidate - time.time()))
        candidate += 60
    return 3600.0


def _load_automations() -> Dict[str, Dict[str, Any]]:
    if not AUTO_FILE.exists():
        return {}
    try:
        data = json.loads(AUTO_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_automations(reg: Dict[str, Dict[str, Any]]) -> None:
    AUTO_FILE.write_text(json.dumps(reg, indent=2), encoding="utf-8")


def _automation_worker(
    auto_id: str,
    name: str,
    directive: str,
    interval_sec: int,
    max_runs: int,
    cron_expr: str = "",
    initial_runs: int = 0,
    wait_first: bool = False,
) -> None:
    from friday.executor.agent import run_unlimited_code_task

    stop_evt = _AUTO_STOP_EVENTS[auto_id]
    runs = int(initial_runs)

    if wait_first:
        delay = _compute_next_cron_delay(cron_expr) if cron_expr else max(10, int(interval_sec))
        if stop_evt.wait(timeout=delay):
            return

    while not stop_evt.is_set():
        if max_runs > 0 and runs >= max_runs:
            break
        runs += 1
        event_bus.emit("automation_run_start", {"auto_id": auto_id, "name": name, "run": runs})
        try:
            out = run_unlimited_code_task(
                f"[Scheduled Automation '{name}' Run #{runs}]\n{directive}",
                max_steps=40,
                max_epochs=1,
                cancel_event=stop_evt,
            )
            status_val = "running"
        except Exception as exc:
            out = f"Automation run error: {exc}"
            status_val = "running"

        with _AUTO_LOCK:
            reg = _load_automations()
            rec = reg.get(auto_id, {})
            rec.update({
                "runs_completed": runs,
                "last_run_at": time.time(),
                "last_output": out[-2000:],
                "status": "completed" if (max_runs > 0 and runs >= max_runs) else status_val,
            })
            reg[auto_id] = rec
            _save_automations(reg)

        event_bus.emit("automation_run_complete", {"auto_id": auto_id, "name": name, "run": runs})
        if max_runs > 0 and runs >= max_runs:
            break
        delay = _compute_next_cron_delay(cron_expr) if cron_expr else max(10, int(interval_sec))
        stop_evt.wait(timeout=delay)

    with _AUTO_LOCK:
        reg = _load_automations()
        if auto_id in reg and reg[auto_id].get("status") == "running":
            reg[auto_id]["status"] = "stopped" if stop_evt.is_set() else "completed"
            _save_automations(reg)


def resume_saved_automations() -> int:
    """Re-attach background worker threads for running automations persisted before restart."""
    resumed = 0
    with _AUTO_LOCK:
        reg = _load_automations()
        for aid, rec in reg.items():
            if rec.get("status") != "running":
                continue
            existing = _AUTO_THREADS.get(aid)
            if existing and existing.is_alive():
                continue
            stop_evt = threading.Event()
            _AUTO_STOP_EVENTS[aid] = stop_evt
            t = threading.Thread(
                target=_automation_worker,
                args=(
                    aid,
                    rec.get("name", aid),
                    rec.get("directive", ""),
                    int(rec.get("interval_seconds", 3600)),
                    int(rec.get("max_runs", 0)),
                    str(rec.get("cron_expr", "") or ""),
                    int(rec.get("runs_completed", 0)),
                    True,
                ),
                daemon=True,
                name=f"Automation-{aid}",
            )
            _AUTO_THREADS[aid] = t
            t.start()
            resumed += 1
    if resumed:
        log.info(f"Resumed {resumed} persisted automation job(s)")
    return resumed


@tool
def schedule_automation(
    name: str,
    directive: str,
    interval_seconds: int = 3600,
    max_runs: int = 0,
    cron_expr: str = "",
) -> str:
    """
    Schedule a recurring background autonomous FRIDAY task (supports interval_seconds OR 5-field cron_expr like '*/5 * * * *').
    Persisted across restarts and runs until stopped or max_runs is reached (0 = unlimited).

    Args:
        name: Human-readable automation name.
        directive: Full engineering/verification directive to run each cycle.
        interval_seconds: Wait duration between runs in seconds (minimum 10 when cron_expr is empty).
        max_runs: Total run limit (0 = unlimited continuous schedule).
        cron_expr: Optional 5-field cron schedule (e.g. '0 * * * *', '*/15 * * * *').

    Returns:
        JSON handle with auto_id and schedule status.
    """
    clean_cron = cron_expr.strip()
    if clean_cron:
        _compute_next_cron_delay(clean_cron)

    auto_id = f"auto_{uuid.uuid4().hex[:8]}"
    stop_evt = threading.Event()
    _AUTO_STOP_EVENTS[auto_id] = stop_evt
    safe_interval = max(10, int(interval_seconds))
    entry = {
        "auto_id": auto_id,
        "name": name,
        "directive": directive,
        "interval_seconds": safe_interval,
        "cron_expr": clean_cron,
        "max_runs": int(max_runs),
        "runs_completed": 0,
        "status": "running",
        "last_output": "",
        "created_at": time.time(),
        "last_run_at": 0.0,
    }
    with _AUTO_LOCK:
        reg = _load_automations()
        reg[auto_id] = entry
        _save_automations(reg)

    t = threading.Thread(
        target=_automation_worker,
        args=(auto_id, name, directive, safe_interval, int(max_runs), clean_cron),
        daemon=True,
        name=f"Automation-{auto_id}",
    )
    _AUTO_THREADS[auto_id] = t
    t.start()
    event_bus.emit("automation_scheduled", {"auto_id": auto_id, "name": name, "interval_seconds": safe_interval, "cron_expr": clean_cron})
    return json.dumps(entry, indent=2)


@tool
def list_automations() -> str:
    """
    List all scheduled FRIDAY background automations and their run logs.

    Returns:
        JSON array of automation entries.
    """
    with _AUTO_LOCK:
        reg = _load_automations()
        return json.dumps(sorted(reg.values(), key=lambda x: x.get("created_at", 0), reverse=True), indent=2)


@tool
def stop_automation(auto_id: str) -> str:
    """
    Stop a recurring background automation by auto_id (or 'all').

    Args:
        auto_id: Automation ID to cancel, or 'all'.

    Returns:
        Confirmation message.
    """
    with _AUTO_LOCK:
        reg = _load_automations()
        targets = (
            [aid for aid, a in reg.items() if a.get("status") == "running"]
            if auto_id == "all"
            else ([auto_id] if auto_id in reg else [])
        )
        if not targets:
            return f"No automation found matching '{auto_id}'."
        for aid in targets:
            evt = _AUTO_STOP_EVENTS.get(aid)
            if evt:
                evt.set()
            reg[aid]["status"] = "stopped"
        _save_automations(reg)
    return f"Stopped automation(s): {', '.join(targets)}"


def trigger_automation_now(auto_id: str) -> Dict[str, Any]:
    """Immediately queue one asynchronous execution run for an existing automation."""
    from friday.executor.agent import run_unlimited_code_task

    with _AUTO_LOCK:
        reg = _load_automations()
        rec = reg.get(auto_id)
        if not rec:
            return {"error": f"Automation '{auto_id}' not found."}
        name = str(rec.get("name", auto_id))
        directive = str(rec.get("directive", ""))

    def _run_once():
        event_bus.emit("automation_run_start", {"auto_id": auto_id, "name": name, "manual": True})
        try:
            out = run_unlimited_code_task(
                f"[Manual Trigger '{name}']\n{directive}",
                max_steps=40,
                max_epochs=1,
            )
        except Exception as exc:
            out = f"Trigger error: {exc}"
        with _AUTO_LOCK:
            r2 = _load_automations()
            if auto_id in r2:
                r2[auto_id]["runs_completed"] = int(r2[auto_id].get("runs_completed", 0)) + 1
                r2[auto_id]["last_run_at"] = time.time()
                r2[auto_id]["last_output"] = out[-2000:]
                _save_automations(r2)
        event_bus.emit("automation_run_complete", {"auto_id": auto_id, "name": name, "manual": True})

    threading.Thread(target=_run_once, daemon=True, name=f"AutoOnce-{auto_id}").start()
    return {"status": "triggered", "auto_id": auto_id, "name": name}


def get_cross_compat_sources() -> Dict[str, Any]:
    """Inspect hierarchical cross-compatible rules & skills discovery status across .friday and .agents."""
    sources = []
    for rf in ROOT_RULE_FILES:
        sources.append({"path": rf.name, "kind": "root_rule", "exists": rf.exists()})
    for rdir in [RULES_DIR, *ALT_RULES_DIRS]:
        rel = rdir.relative_to(PROJECT_ROOT).as_posix()
        files = [f.name for f in sorted(rdir.glob("*.md"))] if rdir.exists() else []
        sources.append({"path": rel, "kind": "rules_dir", "exists": rdir.exists(), "count": len(files), "files": files[:15]})
    for sdir in [SKILLS_DIR, *ALT_SKILLS_DIRS]:
        rel = sdir.relative_to(PROJECT_ROOT).as_posix()
        skills = [p.parent.name for p in sorted(sdir.glob("*/SKILL.md"))] if sdir.exists() else []
        sources.append({"path": rel, "kind": "skills_dir", "exists": sdir.exists(), "count": len(skills), "skills": skills[:15]})
    return {"sources": sources}

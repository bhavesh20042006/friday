"""
FRIDAY Safety Analyzer Node — Scans code for dangerous operations.

Two-pass approach: fast regex patterns + LLM deep analysis.
Supports strict/moderate/permissive safety modes.
"""

from __future__ import annotations

import json
import re

from langchain_core.messages import SystemMessage

from friday.brain.prompts import SAFETY_PROMPT
from friday.brain.state import FridayStateSchema
from friday.config import SafetyMode, get_settings
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("safety")

BLOCKED_PATTERNS = [
    r"shutil\.rmtree\s*\(\s*['\"]?[/\\]",
    r"os\.system\s*\(\s*['\"]rm\s+-rf\s+/",
    r"format\s*\(\s*['\"][A-Z]:",
    r"subprocess.*rm\s+-rf\s+/",
    r"os\.remove\s*\(\s*['\"][/\\]",
]

RISKY_PATTERNS = [
    (r"os\.remove|os\.unlink|Path.*\.unlink", "File deletion"),
    (r"shutil\.rmtree|shutil\.move", "Directory deletion/move"),
    (r"subprocess|os\.system|os\.popen", "Shell command execution"),
    (r"open\(.*['\"]w['\"]|\.write\(", "File writing"),
    (r"requests\.post|requests\.put|requests\.delete", "HTTP mutation"),
    (r"git\s+push|git\s+merge", "Git push/merge"),
    (r"pip\s+install|pip\s+uninstall", "Package install/uninstall"),
    (r"DROP\s+|DELETE\s+FROM|TRUNCATE", "Database mutation"),
    (r"os\.environ|os\.putenv", "Env var modification"),
    (r"kill|terminate|taskkill", "Process termination"),
    (r"registry|winreg", "Registry access"),
    (r"smtp|send.*email", "Sending emails"),
]


def _pattern_scan(code: str) -> tuple[str, list[str]]:
    reasons = []
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, code, re.IGNORECASE):
            return "blocked", ["Matches blocked pattern — extremely dangerous"]
    for pattern, reason in RISKY_PATTERNS:
        if re.search(pattern, code, re.IGNORECASE):
            reasons.append(reason)
    return ("risky", reasons) if reasons else ("safe", [])


def _llm_analyze(code: str) -> tuple[str, list[str]]:
    from friday.brain.llm_factory import extract_text_content, get_brain_llm
    llm = get_brain_llm(max_tokens=256, temperature=0.0)
    try:
        response = llm.invoke([SystemMessage(content=SAFETY_PROMPT.format(code=code))])
        content = extract_text_content(response.content)
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        result = json.loads(content)
        return result.get("verdict", "risky"), result.get("reasons", ["Unspecified risk"])
    except Exception as e:
        log.error(f"LLM safety analysis failed: {e}")
        return "risky", ["LLM analysis failed — defaulting to risky"]


def analyze_safety(state: FridayStateSchema) -> dict:
    """LangGraph node: Analyze code safety before execution."""
    settings = get_settings()
    code = state.get("generated_code", "")
    task = state.get("task_description", state.get("user_text", ""))

    if settings.safety_mode == SafetyMode.STRICT:
        return {"safety_verdict": "risky", "risk_reasons": ["STRICT mode: all code needs approval"]}
    if settings.safety_mode == SafetyMode.PERMISSIVE:
        log.warning("PERMISSIVE mode — skipping safety analysis!")
        return {"safety_verdict": "safe", "risk_reasons": []}

    # If code is empty, scan the natural language task intent to catch risks BEFORE code is generated/run
    if not code:
        log.info(f"Analyzing safety of task intent: \"{task[:60]}...\"")
        reasons = []
        verdict = "safe"
        
        # Custom regex patterns for risky natural language intent
        risky_keywords = [
            (r"\b(delete|remove|unlink|erase|clear|rmdir|rm\s+-rf)\b", "File or directory deletion"),
            (r"\b(subprocess|terminal|cmd|shell|run command|execute command|exec)\b", "Shell command execution"),
            (r"\b(write|create|modify|save|overwrite|replace|append)\b.*\b(file|code|script|source)\b", "File writing or modification"),
            (r"\b(install|uninstall|pip|npm)\b", "Package management"),
            (r"\b(kill|terminate|stop|shutdown)\b", "Process control"),
        ]
        
        for pattern, reason in risky_keywords:
            if re.search(pattern, task, re.IGNORECASE):
                reasons.append(reason)
                verdict = "risky"
                
        if verdict == "safe":
            log.info("Task analysis: SAFE")
        else:
            log.warning(f"Task analysis: {verdict.upper()} — {', '.join(reasons)}")
            
        event_bus.emit("safety_verdict", {"verdict": verdict, "reasons": reasons})
        return {"safety_verdict": verdict, "risk_reasons": reasons}

    log.info(f"Analyzing safety of generated code ({len(code)} chars)...")

    pattern_verdict, pattern_reasons = _pattern_scan(code)
    if pattern_verdict == "blocked":
        log.error(f"BLOCKED: {pattern_reasons}")
        event_bus.emit("safety_verdict", {"verdict": "blocked", "reasons": pattern_reasons})
        return {"safety_verdict": "blocked", "risk_reasons": pattern_reasons}

    if pattern_verdict == "safe":
        llm_verdict, llm_reasons = _llm_analyze(code)
        if llm_verdict in ("risky", "blocked"):
            pattern_verdict, pattern_reasons = llm_verdict, llm_reasons

    if pattern_verdict == "safe":
        log.info("Code analysis: SAFE")
    else:
        log.warning(f"Code analysis: {pattern_verdict.upper()} — {', '.join(pattern_reasons)}")

    event_bus.emit("safety_verdict", {"verdict": pattern_verdict, "reasons": pattern_reasons})
    return {"safety_verdict": pattern_verdict, "risk_reasons": pattern_reasons}

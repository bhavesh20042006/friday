"""
FRIDAY Continuous Learning Module.

Extracts "Lessons Learned" from autonomous task execution traces
and stores them to be injected into future system prompts.
"""

from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime
import asyncio

from friday.config import DATA_DIR
from friday.utils.logger import get_logger
from langchain_core.messages import HumanMessage, SystemMessage
from friday.brain.llm_factory import extract_text_content, get_brain_llm

log = get_logger("learning")

KNOWLEDGE_DIR = DATA_DIR / "knowledge"
LEARNINGS_FILE = KNOWLEDGE_DIR / "learnings.json"

def _ensure_learnings_file():
    KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
    if not LEARNINGS_FILE.exists():
        with open(LEARNINGS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)

_ensure_learnings_file()

def get_recent_learnings(limit: int = 3) -> list[dict]:
    """Retrieve the most recent learnings."""
    try:
        with open(LEARNINGS_FILE, "r", encoding="utf-8") as f:
            learnings = json.load(f)
            return learnings[-limit:] if learnings else []
    except Exception as e:
        log.error(f"Failed to read learnings: {e}")
        return []

async def synthesize_learning(goal: str, result: str = "", error: str = None, action_summary: str = None) -> dict:
    """
    Reflect on the execution trace of a task and synthesize a lesson.
    """
    effective_result = result or action_summary or "Action completed."
    llm = get_brain_llm(max_tokens=256)
    
    status = "FAILED" if error else "SUCCESS"
    trace = f"Goal: {goal}\nStatus: {status}\n"
    if error:
        trace += f"Error Trace: {error}\n"
    else:
        trace += f"Result: {effective_result}\n"

    sys_prompt = (
        "You are FRIDAY's Deep Reflection Engine. "
        "Analyze the following execution trace of an autonomous background task. "
        "Extract ONE concrete, actionable 'Lesson Learned' that will help FRIDAY improve in the future. "
        "If it failed, the lesson should explain what NOT to do or what alternative approach to take. "
        "If it succeeded, the lesson should generalize the successful strategy. "
        "Output ONLY the lesson in a single, clear sentence."
    )

    try:
        decision = await asyncio.to_thread(
            llm.invoke,
            [SystemMessage(content=sys_prompt), HumanMessage(content=trace)]
        )
        lesson_text = extract_text_content(decision.content)
        
        learning_record = {
            "timestamp": datetime.now().isoformat(),
            "status": status,
            "goal": goal,
            "lesson": lesson_text
        }
        
        # Save to file
        with open(LEARNINGS_FILE, "r", encoding="utf-8") as f:
            learnings = json.load(f)
            
        learnings.append(learning_record)
        
        with open(LEARNINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(learnings, f, indent=4)
            
        log.info(f"Synthesized New Lesson: {lesson_text}")
        return learning_record
        
    except Exception as e:
        log.error(f"Failed to synthesize learning: {e}")
        return {}

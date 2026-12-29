"""
FRIDAY Autonomous Self-Evolving Agent Core (AGICore)
Designed for Bhavesh Khullar.

Operates in LIMITLESS mode with full self-modification,
continuous thinking loop (Perceive -> Plan -> Act -> Reflect -> Learn),
long-term database persistence, and vector memory grounding.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
import hashlib
import sqlite3
import os
import sys
import psutil
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path

from friday.config import DATA_DIR, get_settings
from friday.utils.logger import get_logger

log = get_logger("agi_core")


@dataclass
class ThoughtProcess:
    """Represents a single step in FRIDAY's reasoning chain."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: float = field(default_factory=time.time)
    task: str = ""
    reasoning: str = ""
    action_taken: str = ""
    result: str = ""
    confidence: float = 1.0  # 0.0 to 1.0
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GoalState:
    """Represents the current state of a high-level autonomous goal."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    goal: str = ""
    subtasks: List[Dict[str, Any]] = field(default_factory=list)
    status: str = "active"  # active, paused, completed, failed
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)
    attempts: int = 0
    max_attempts: int = 5

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AGICore:
    """
    The core engine for FRIDAY's autonomous operation.
    Manages the autonomous loop: Perceive -> Plan -> Act -> Reflect -> Learn.
    """

    def __init__(self, user_name: str = "Bhavesh", security_level: str = "LIMITLESS"):
        self.user_name = user_name
        self.security_level = security_level
        self.thought_history: List[ThoughtProcess] = []
        self.active_goals: List[GoalState] = []
        self._is_running: bool = False
        self._db_path = DATA_DIR / "agi_core.db"
        self._init_db()
        self._load_active_goals()
        log.info(f"F.R.I.D.A.Y. AGI Core initialized | Operator: {self.user_name} | Mode: {self.security_level}")

    def _init_db(self):
        """Initialize SQLite persistence for thoughts and goals."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS thoughts (
                        id TEXT PRIMARY KEY,
                        timestamp REAL,
                        task TEXT,
                        reasoning TEXT,
                        action_taken TEXT,
                        result TEXT,
                        confidence REAL,
                        error TEXT
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS goals (
                        id TEXT PRIMARY KEY,
                        goal TEXT,
                        subtasks TEXT,
                        status TEXT,
                        created_at REAL,
                        last_updated REAL,
                        attempts INTEGER,
                        max_attempts INTEGER
                    )
                """)
                conn.commit()
        except Exception as e:
            log.error(f"Failed to initialize AGI Core database: {e}")

    def _save_thought(self, thought: ThoughtProcess):
        """Persist thought step to database."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO thoughts 
                    (id, timestamp, task, reasoning, action_taken, result, confidence, error)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    thought.id, thought.timestamp, thought.task,
                    thought.reasoning, thought.action_taken, thought.result,
                    thought.confidence, thought.error
                ))
                conn.commit()
            self.thought_history.append(thought)
            if len(self.thought_history) > 100:
                self.thought_history.pop(0)
        except Exception as e:
            log.warning(f"Failed to persist thought {thought.id}: {e}")

    def _save_goal(self, goal: GoalState):
        """Persist or update goal state in database."""
        try:
            goal.last_updated = time.time()
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO goals 
                    (id, goal, subtasks, status, created_at, last_updated, attempts, max_attempts)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    goal.id, goal.goal, json.dumps(goal.subtasks),
                    goal.status, goal.created_at, goal.last_updated,
                    goal.attempts, goal.max_attempts
                ))
                conn.commit()
        except Exception as e:
            log.warning(f"Failed to persist goal {goal.id}: {e}")

    def _load_active_goals(self):
        """Load pending or active goals from database."""
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, goal, subtasks, status, created_at, last_updated, attempts, max_attempts FROM goals WHERE status = 'active'")
                rows = cursor.fetchall()
                for row in rows:
                    subtasks = json.loads(row[2]) if row[2] else []
                    self.active_goals.append(GoalState(
                        id=row[0], goal=row[1], subtasks=subtasks,
                        status=row[3], created_at=row[4], last_updated=row[5],
                        attempts=row[6], max_attempts=row[7]
                    ))
            log.info(f"Loaded {len(self.active_goals)} active goals from memory.")
        except Exception as e:
            log.warning(f"Could not load active goals: {e}")

    # =========================================================================
    # PERCEIVE: Analyze environment, system metrics, lessons & user preferences
    # =========================================================================
    async def perceive(self) -> Dict[str, Any]:
        """
        Gathers system vitals, battery status, memory database, and recent learnings.
        """
        perception: Dict[str, Any] = {
            "timestamp": time.time(),
            "operator": self.user_name,
            "security_level": self.security_level,
            "cpu_percent": psutil.cpu_percent(),
            "ram_percent": psutil.virtual_memory().percent,
            "battery": None,
            "recent_lessons": [],
            "pending_goals": len(self.active_goals),
        }

        # Battery check
        try:
            batt = psutil.sensors_battery()
            if batt:
                perception["battery"] = {
                    "percent": batt.percent,
                    "power_plugged": batt.power_plugged
                }
        except Exception:
            pass

        # Retrieve World Model context
        try:
            from friday.brain.world_model import get_world_model
            wm = get_world_model()
            perception["world_model_summary"] = wm.get_relevant_context(self.user_name)
        except Exception as e:
            log.debug(f"World model perception bypassed: {e}")

        # Retrieve active meta-horizon goals
        try:
            from friday.brain.meta_planner import get_meta_planner
            mp = get_meta_planner()
            perception["active_meta_goals"] = [g["title"] for g in mp.get_all_goals() if g["status"] == "active"]
        except Exception as e:
            log.debug(f"Meta-planner perception bypassed: {e}")

        # Retrieve recent lessons learned
        try:
            from friday.brain.continuous_learning import get_recent_learnings
            learnings = get_recent_learnings(limit=4)
            perception["recent_lessons"] = [l.get("lesson", "") for l in learnings if "lesson" in l]
        except Exception as e:
            log.debug(f"Could not fetch recent lessons: {e}")

        log.debug(f"Perception compiled: {perception['cpu_percent']}% CPU, {len(perception['recent_lessons'])} lessons.")
        return perception

    # =========================================================================
    # PLAN: Formulate or break down goals into executable subtasks
    # =========================================================================
    async def plan(self, perception: Dict[str, Any], goal_override: Optional[str] = None) -> GoalState:
        """
        Formulate an intelligent goal based on perception or continue an existing goal.
        """
        from friday.brain.llm_factory import extract_text_content, get_brain_llm
        from langchain_core.messages import SystemMessage, HumanMessage

        # If there is already an active goal with pending subtasks, return it
        for active in self.active_goals:
            uncompleted = [st for st in active.subtasks if st.get("status") != "completed"]
            if uncompleted:
                return active

        llm = get_brain_llm(max_tokens=600, temperature=0.6)

        lessons_text = "\n".join(f"- {l}" for l in perception["recent_lessons"]) if perception["recent_lessons"] else "None recorded."

        if goal_override:
            plan_prompt = (
                f"You are FRIDAY AGI Core. Operator {self.user_name} has requested the following goal:\n"
                f"'{goal_override}'\n\n"
                f"Break this goal down into 1 to 3 concrete, achievable Python/system subtasks.\n"
                f"Respond ONLY in valid JSON format:\n"
                f'{{"goal": "{goal_override}", "subtasks": [{{"task": "description", "action_type": "code|search|tool", "status": "pending"}}]}}'
            )
        else:
            plan_prompt = (
                f"You are FRIDAY AGI Core in LIMITLESS autonomous mode.\n"
                f"Operator: {self.user_name}\n"
                f"Recent System Lessons Learned:\n{lessons_text}\n\n"
                "Formulate ONE specific, high-impact self-improvement goal to improve your backend architecture, "
                "tools, memory, or knowledge capabilities. Break it into 1 to 2 concrete subtasks.\n"
                "Respond ONLY in valid JSON format:\n"
                '{"goal": "High-level goal sentence", "subtasks": [{"task": "Subtask 1 action", "action_type": "code|search|tool", "status": "pending"}]}'
            )

        try:
            resp = await asyncio.to_thread(
                llm.invoke,
                [SystemMessage(content="You are an autonomous AI planner. Output strictly valid JSON without markdown wrapping."),
                 HumanMessage(content=plan_prompt)]
            )
            raw = extract_text_content(resp.content)
            if raw.startswith("```json"):
                raw = raw[7:]
            if raw.startswith("```"):
                raw = raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
            raw = raw.strip()

            parsed = json.loads(raw)
            goal_obj = GoalState(
                goal=parsed.get("goal", goal_override or "Continuous self-optimization"),
                subtasks=parsed.get("subtasks", [{"task": "Analyze codebase", "status": "pending"}]),
            )
        except Exception as e:
            log.warning(f"Plan formulation fallback due to: {e}")
            goal_obj = GoalState(
                goal=goal_override or "Optimize system intelligence and tools",
                subtasks=[{"task": "Verify system integrity and memory indices", "action_type": "code", "status": "pending"}]
            )

        self.active_goals.append(goal_obj)
        self._save_goal(goal_obj)
        log.info(f"Goal Planned: '{goal_obj.goal}' with {len(goal_obj.subtasks)} subtask(s).")
        return goal_obj

    # =========================================================================
    # ACT: Execute action using CodeAgent or targeted tool
    # =========================================================================
    async def act(self, goal: GoalState, subtask: Dict[str, Any]) -> ThoughtProcess:
        """
        Executes the subtask using FRIDAY's CodeAgent or direct system tools.
        """
        from friday.executor.agent import get_code_agent

        task_desc = subtask.get("task", goal.goal)
        log.info(f"AGI Core ACT: Executing '{task_desc}'...")

        thought = ThoughtProcess(
            task=task_desc,
            reasoning=f"Executing subtask under goal: {goal.goal}",
            action_taken=subtask.get("action_type", "code_execution")
        )

        try:
            agent = await asyncio.to_thread(get_code_agent)
            execution_prompt = (
                f"AUTONOMOUS AGI TASK: {task_desc}\n"
                f"OPERATOR: {self.user_name}\n"
                "RULES: Write clean Python code, use existing tools where appropriate, "
                "and if you create a new tool use write_and_install_new_tool. "
                "Always return the final outcome with final_answer."
            )
            result = await asyncio.to_thread(agent.run, execution_prompt)
            thought.result = str(result)
            thought.confidence = 0.95
            subtask["status"] = "completed"
            log.info(f"AGI Core ACT Success: {thought.result[:120]}...")

        except Exception as err:
            thought.error = str(err)
            thought.confidence = 0.2
            thought.result = "Failed"
            subtask["status"] = "failed"
            goal.attempts += 1
            log.error(f"AGI Core ACT Error: {err}")

            # Trigger Autonomous Self-Healing for code errors
            try:
                import traceback
                tb = traceback.format_exc()
                from friday.brain.self_healer import get_self_healer
                healer = get_self_healer()
                heal_res = await healer.heal_from_traceback_async(tb)
                if heal_res.get("status") == "applied":
                    thought.reasoning += f" [Self-Healing applied verified patch to {heal_res.get('target_file')}]"
            except Exception as heal_err:
                log.debug(f"Self-healing attempt bypassed: {heal_err}")

        self._save_thought(thought)
        self._save_goal(goal)
        return thought

    # =========================================================================
    # REFLECT: Evaluate outcome, analyze errors & determine confidence
    # =========================================================================
    async def reflect(self, thought: ThoughtProcess, goal: GoalState) -> Dict[str, Any]:
        """
        Reflects on the thought outcome, extracting insight and detecting flaws.
        """
        reflection: Dict[str, Any] = {
            "thought_id": thought.id,
            "success": thought.error is None,
            "goal": goal.goal,
            "task": thought.task,
            "lesson": "",
            "requires_retry": False
        }

        if thought.error:
            reflection["lesson"] = f"Action '{thought.task[:60]}' failed due to: {thought.error[:100]}. Needs alternative approach."
            reflection["requires_retry"] = goal.attempts < goal.max_attempts
            log.warning(f"Reflection: Action failed (Attempt {goal.attempts}/{goal.max_attempts}).")
        else:
            reflection["lesson"] = f"Successfully executed '{thought.task[:60]}'. Result verified."
            log.info(f"Reflection: Action succeeded with confidence {thought.confidence:.2f}.")

        # Check if all subtasks in goal are completed
        all_done = all(st.get("status") == "completed" for st in goal.subtasks)
        if all_done:
            goal.status = "completed"
            self._save_goal(goal)
            log.info(f"Goal '{goal.goal}' marked as COMPLETED ✓")

        return reflection

    # =========================================================================
    # LEARN: Permanently synthesize lessons into Long-Term Memory
    # =========================================================================
    async def learn(self, reflection: Dict[str, Any], goal: GoalState):
        """
        Permanently writes lessons into FRIDAY's memory and knowledge base.
        """
        from friday.brain.continuous_learning import synthesize_learning
        try:
            lesson_str = reflection.get("lesson", "")
            if lesson_str:
                await synthesize_learning(
                    goal=goal.goal,
                    action_summary=f"Task: {reflection.get('task')} | Result: {'Success' if reflection.get('success') else 'Failed'}",
                    error=reflection.get("lesson") if not reflection.get("success") else None
                )
                log.info(f"AGI Core LEARN: Synthesized permanent memory -> '{lesson_str[:80]}...'")

            # Update World Model with newly discovered knowledge & temporal state
            try:
                from friday.brain.world_model import get_world_model
                wm = get_world_model()
                wm.add_entity(
                    entity_id=f"goal_{goal.id}",
                    name=goal.goal[:60],
                    entity_type="goal",
                    properties={"status": goal.status, "attempts": goal.attempts}
                )
                wm.add_relationship(
                    source="friday",
                    relation_type="PURSUES_GOAL",
                    target=f"goal_{goal.id}",
                    is_current=(goal.status == "active")
                )
            except Exception as wme:
                log.debug(f"World model update bypassed in learn(): {wme}")
        except Exception as e:
            log.warning(f"Failed to synthesize learning: {e}")

    # =========================================================================
    # RUN SINGLE CYCLE: Perceive -> Plan -> Act -> Reflect -> Learn
    # =========================================================================
    async def run_cycle(self, goal_override: Optional[str] = None) -> ThoughtProcess:
        """
        Executes one complete cognitive iteration of the AGI Core.
        """
        log.info("--- Starting AGI Core Cognitive Cycle ---")
        perception = await self.perceive()
        goal = await self.plan(perception, goal_override=goal_override)

        # Find next pending subtask
        pending_subtasks = [st for st in goal.subtasks if st.get("status") == "pending"]
        subtask = pending_subtasks[0] if pending_subtasks else {"task": goal.goal, "action_type": "code", "status": "pending"}

        thought = await self.act(goal, subtask)
        reflection = await self.reflect(thought, goal)
        await self.learn(reflection, goal)

        log.info(f"--- Completed AGI Core Cognitive Cycle [Thought #{thought.id}] ---")
        return thought

    # =========================================================================
    # CONTINUOUS AUTONOMOUS ENGINE (Background Thread / Daemon)
    # =========================================================================
    async def _autonomous_engine_loop(self, interval_seconds: int = 300):
        """Continuous background daemon loop."""
        log.info("FRIDAY AGI Core Autonomous Engine running in continuous background mode...")
        self._is_running = True

        while self._is_running:
            try:
                # Dynamic process throttling
                try:
                    p = psutil.Process(os.getpid())
                    if sys.platform == "win32":
                        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                except Exception:
                    pass

                # In event-driven architecture, stand by and yield priority to user requests
                await asyncio.sleep(interval_seconds)

                # Check if there are active goals to advance
                has_pending = any(
                    any(st.get("status") == "pending" for st in g.subtasks)
                    for g in self.active_goals if g.status == "active"
                )
                if has_pending and self._is_running:
                    await self.run_cycle()

            except asyncio.CancelledError:
                log.info("AGI Core Autonomous Engine loop cancelled.")
                break
            except Exception as e:
                log.error(f"Exception in AGI Core loop: {e}", exc_info=True)
                await asyncio.sleep(60)

    def start_background_engine(self, interval_seconds: int = 300):
        """Start the autonomous engine and event-driven signals monitor."""
        if self._is_running:
            log.info("AGI Core background engine is already running.")
            return

        # Start event-driven signals monitor (Watchdog, psutil, cron)
        try:
            from friday.brain.events_engine import start_events_engine
            start_events_engine()
        except Exception as e:
            log.warning(f"Could not start events engine: {e}")

        loop = asyncio.get_event_loop()
        loop.create_task(self._autonomous_engine_loop(interval_seconds=interval_seconds))
        log.info("AGI Core background engine task launched.")

    def stop_background_engine(self):
        """Stop the autonomous background engine and events monitor."""
        self._is_running = False
        try:
            from friday.brain.events_engine import stop_events_engine
            stop_events_engine()
        except Exception:
            pass
        log.info("AGI Core background engine stopped.")

    def get_thought_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieve recent thought processes for HUD or inspection."""
        return [t.to_dict() for t in self.thought_history[-limit:]]

    def get_active_goals(self) -> List[Dict[str, Any]]:
        """Retrieve current goals."""
        return [g.to_dict() for g in self.active_goals]


# Singleton instance
_global_agi_core: Optional[AGICore] = None


def get_agi_core() -> AGICore:
    """Retrieve or initialize the global AGICore singleton."""
    global _global_agi_core
    if _global_agi_core is None:
        _global_agi_core = AGICore(user_name="Bhavesh", security_level="LIMITLESS")
    return _global_agi_core

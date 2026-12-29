"""
FRIDAY Long-Horizon Meta-Planner Layer.

Takes high-level strategic directives (e.g., "Optimize Server Performance", "Expand Autonomous Skills")
and recursively decomposes them into a 3-tier hierarchical execution roadmap:
  1. Strategic Vision (High-Level Meta-Goal)
  2. Weekly Milestones (Structural phases)
  3. Daily Objectives (Milestone milestones)
  4. Hourly Subtasks (Atomic actionable code/search steps)

Supports pausing, resuming, re-prioritizing, and adaptive goal re-alignment based on new perception signals.
"""

from __future__ import annotations

import asyncio
import json
import sqlite3
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple

from friday.config import DATA_DIR
from friday.utils.logger import get_logger

log = get_logger("meta_planner")

_DB_PATH = DATA_DIR / "agi_core.db"


@dataclass
class HourlySubtask:
    """Atomic, hourly-level executable subtask."""
    id: str = field(default_factory=lambda: f"sub-{str(uuid.uuid4())[:6]}")
    task: str = ""
    action_type: str = "code"  # code, search, tool, inspect
    status: str = "pending"  # pending, in_progress, completed, failed
    result: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DailyObjective:
    """Mid-tier daily objective."""
    id: str = field(default_factory=lambda: f"obj-{str(uuid.uuid4())[:6]}")
    title: str = ""
    status: str = "pending"  # pending, in_progress, completed
    hourly_subtasks: List[HourlySubtask] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "hourly_subtasks": [st.to_dict() for st in self.hourly_subtasks]
        }


@dataclass
class WeeklyMilestone:
    """High-tier weekly milestone."""
    id: str = field(default_factory=lambda: f"mls-{str(uuid.uuid4())[:6]}")
    title: str = ""
    status: str = "pending"  # pending, in_progress, completed
    daily_objectives: List[DailyObjective] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "daily_objectives": [obj.to_dict() for obj in self.daily_objectives]
        }


@dataclass
class MetaHorizonGoal:
    """Top-level strategic goal spanning long horizons."""
    id: str = field(default_factory=lambda: f"meta-{str(uuid.uuid4())[:6]}")
    title: str = ""
    description: str = ""
    priority: int = 2  # 1 = Critical, 2 = High, 3 = Normal, 4 = Low
    status: str = "active"  # active, paused, completed, failed
    pause_reason: Optional[str] = None
    weekly_milestones: List[WeeklyMilestone] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "status": self.status,
            "pause_reason": self.pause_reason,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
            "weekly_milestones": [wm.to_dict() for wm in self.weekly_milestones]
        }


class MetaPlanner:
    """
    Orchestrates the decomposition, lifecycle, and dynamic re-alignment
    of long-horizon goals into actionable execution trees.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or _DB_PATH
        self.meta_goals: List[MetaHorizonGoal] = []
        self._init_db()
        self._load_goals()
        log.info(f"MetaPlanner initialized | Active Meta-Goals: {len([g for g in self.meta_goals if g.status == 'active'])}")

    def _init_db(self):
        """Initialize meta_horizon_goals table."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS meta_horizon_goals (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    priority INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    pause_reason TEXT,
                    goal_data TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    last_updated REAL NOT NULL
                )
            """)
            conn.commit()

    def _load_goals(self):
        """Load stored meta-horizon goals from database."""
        self.meta_goals.clear()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, title, description, priority, status, pause_reason, goal_data, created_at, last_updated FROM meta_horizon_goals")
            for row in cursor.fetchall():
                gid, title, desc, prio, status, pause_reason, data_json, created_at, updated_at = row
                try:
                    data = json.loads(data_json)
                    milestones = []
                    for wm_data in data.get("weekly_milestones", []):
                        objectives = []
                        for obj_data in wm_data.get("daily_objectives", []):
                            subtasks = [HourlySubtask(**st) for st in obj_data.get("hourly_subtasks", [])]
                            objectives.append(DailyObjective(
                                id=obj_data.get("id"),
                                title=obj_data.get("title", ""),
                                status=obj_data.get("status", "pending"),
                                hourly_subtasks=subtasks
                            ))
                        milestones.append(WeeklyMilestone(
                            id=wm_data.get("id"),
                            title=wm_data.get("title", ""),
                            status=wm_data.get("status", "pending"),
                            daily_objectives=objectives
                        ))
                    self.meta_goals.append(MetaHorizonGoal(
                        id=gid,
                        title=title,
                        description=desc,
                        priority=prio,
                        status=status,
                        pause_reason=pause_reason,
                        weekly_milestones=milestones,
                        created_at=created_at,
                        last_updated=updated_at
                    ))
                except Exception as e:
                    log.error(f"Error parsing meta goal {gid}: {e}")

    def _save_goal(self, goal: MetaHorizonGoal):
        """Persist meta-goal into SQLite."""
        now = time.time()
        goal.last_updated = now
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO meta_horizon_goals (id, title, description, priority, status, pause_reason, goal_data, created_at, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,
                    description=excluded.description,
                    priority=excluded.priority,
                    status=excluded.status,
                    pause_reason=excluded.pause_reason,
                    goal_data=excluded.goal_data,
                    last_updated=excluded.last_updated
            """, (
                goal.id, goal.title, goal.description, goal.priority, goal.status,
                goal.pause_reason, json.dumps(goal.to_dict()), goal.created_at, goal.last_updated
            ))
            conn.commit()

    # =========================================================================
    # DECOMPOSITION: High-Level Goal -> 3 Horizons
    # =========================================================================
    async def create_long_horizon_goal(
        self,
        goal_title: str,
        description: str = "",
        priority: int = 2
    ) -> MetaHorizonGoal:
        """
        Decomposes a high-level goal into a multi-tier hierarchy using the LLM.
        """
        from friday.brain.llm_factory import get_brain_llm
        from langchain_core.messages import SystemMessage, HumanMessage

        llm = get_brain_llm(max_tokens=1200, temperature=0.5)

        decomp_prompt = f"""You are the FRIDAY Meta-Planner in LIMITLESS autonomous mode.
Decompose the following high-level goal into a rigorous 3-tier hierarchical execution roadmap:
Goal: '{goal_title}'
Context: '{description}'

Structure the response strictly in JSON:
{{
  "title": "{goal_title}",
  "weekly_milestones": [
    {{
      "title": "Milestone 1 (e.g. Architecture Analysis & Profiling)",
      "daily_objectives": [
        {{
          "title": "Objective 1.1 (e.g. Benchmark existing system latency)",
          "hourly_subtasks": [
            {{
              "task": "Concrete Python/tool action to execute",
              "action_type": "code|search|tool|inspect"
            }}
          ]
        }}
      ]
    }}
  ]
}}

Generate 1 to 2 weekly milestones, each with 1 to 2 daily objectives, and 1 to 2 concrete hourly subtasks.
Respond ONLY in valid JSON."""

        try:
            from friday.brain.llm_factory import extract_text_content
            resp = await asyncio.to_thread(
                llm.invoke,
                [SystemMessage(content="You are an expert AGI planner. Output strictly valid JSON without markdown wrapping."),
                 HumanMessage(content=decomp_prompt)]
            )
            raw = extract_text_content(resp.content)
            if raw.startswith("```json"):
                raw = raw[7:]
            if raw.startswith("```"):
                raw = raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
            parsed = json.loads(raw.strip())
        except Exception as e:
            log.warning(f"Meta-Planner LLM decomposition fallback: {e}")
            parsed = {
                "title": goal_title,
                "weekly_milestones": [
                    {
                        "title": "Phase 1: Analysis and baseline evaluation",
                        "daily_objectives": [
                            {
                                "title": "Inspect codebase performance metrics",
                                "hourly_subtasks": [
                                    {"task": f"Run system diagnostic for '{goal_title}'", "action_type": "code"}
                                ]
                            }
                        ]
                    }
                ]
            }

        milestones = []
        for wm_raw in parsed.get("weekly_milestones", []):
            objectives = []
            for obj_raw in wm_raw.get("daily_objectives", []):
                subtasks = [
                    HourlySubtask(task=st.get("task", ""), action_type=st.get("action_type", "code"))
                    for st in obj_raw.get("hourly_subtasks", [])
                ]
                objectives.append(DailyObjective(
                    title=obj_raw.get("title", ""),
                    hourly_subtasks=subtasks
                ))
            milestones.append(WeeklyMilestone(
                title=wm_raw.get("title", ""),
                daily_objectives=objectives
            ))

        goal = MetaHorizonGoal(
            title=goal_title,
            description=description,
            priority=priority,
            status="active",
            weekly_milestones=milestones
        )

        self.meta_goals.append(goal)
        self._save_goal(goal)
        log.info(f"Meta-Goal created: '{goal.title}' [{goal.id}] with {len(goal.weekly_milestones)} milestone(s).")
        return goal

    # =========================================================================
    # LIFECYCLE MANAGEMENT: Pause, Resume, Re-prioritize
    # =========================================================================
    def pause_goal(self, goal_id: str, reason: str = "Operator paused") -> bool:
        """Pause a goal when priority shifts."""
        for g in self.meta_goals:
            if g.id == goal_id:
                g.status = "paused"
                g.pause_reason = reason
                self._save_goal(g)
                log.info(f"Meta-Goal '{g.title}' [{g.id}] PAUSED. Reason: {reason}")
                return True
        return False

    def resume_goal(self, goal_id: str) -> bool:
        """Resume a paused goal."""
        for g in self.meta_goals:
            if g.id == goal_id:
                g.status = "active"
                g.pause_reason = None
                self._save_goal(g)
                log.info(f"Meta-Goal '{g.title}' [{g.id}] RESUMED.")
                return True
        return False

    def reprioritize(self, goal_id: str, new_priority: int) -> bool:
        """Adjust priority level (1 = highest, 4 = lowest)."""
        for g in self.meta_goals:
            if g.id == goal_id:
                g.priority = new_priority
                self._save_goal(g)
                log.info(f"Meta-Goal '{g.title}' reprioritized to {new_priority}.")
                return True
        return False

    # =========================================================================
    # EXECUTION STEP SELECTION: Traversal to find next actionable task
    # =========================================================================
    def get_next_actionable_subtask(self) -> Optional[Tuple[MetaHorizonGoal, HourlySubtask]]:
        """
        Finds the highest-priority pending hourly subtask across all active meta-goals.
        """
        # Sort active goals by priority (1 is highest)
        active_goals = [g for g in self.meta_goals if g.status == "active"]
        active_goals.sort(key=lambda g: g.priority)

        for goal in active_goals:
            for wm in goal.weekly_milestones:
                if wm.status == "completed":
                    continue
                for obj in wm.daily_objectives:
                    if obj.status == "completed":
                        continue
                    for st in obj.hourly_subtasks:
                        if st.status == "pending":
                            st.status = "in_progress"
                            obj.status = "in_progress"
                            wm.status = "in_progress"
                            self._save_goal(goal)
                            return goal, st

        return None

    def record_subtask_outcome(self, goal: MetaHorizonGoal, subtask: HourlySubtask, success: bool, result: str):
        """
        Records the execution result and bubbles up completion through the hierarchy.
        """
        subtask.status = "completed" if success else "failed"
        subtask.result = result
        subtask.completed_at = time.time()

        # Check Daily Objective completion
        for wm in goal.weekly_milestones:
            for obj in wm.daily_objectives:
                if subtask in obj.hourly_subtasks:
                    if all(st.status == "completed" for st in obj.hourly_subtasks):
                        obj.status = "completed"
                        log.info(f"Objective '{obj.title}' marked COMPLETED ✓")

            # Check Weekly Milestone completion
            if all(obj.status == "completed" for obj in wm.daily_objectives):
                wm.status = "completed"
                log.info(f"Milestone '{wm.title}' marked COMPLETED ✓")

        # Check Meta Goal completion
        if all(wm.status == "completed" for wm in goal.weekly_milestones):
            goal.status = "completed"
            log.info(f"*** Meta-Horizon Goal '{goal.title}' FULLY COMPLETED ✓ ***")

        self._save_goal(goal)

    def get_all_goals(self) -> List[Dict[str, Any]]:
        return [g.to_dict() for g in self.meta_goals]


# Singleton
_global_meta_planner: Optional[MetaPlanner] = None


def get_meta_planner() -> MetaPlanner:
    global _global_meta_planner
    if _global_meta_planner is None:
        _global_meta_planner = MetaPlanner()
    return _global_meta_planner

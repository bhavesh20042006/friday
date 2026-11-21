"""
Master Strategic Deception Engine for FRIDAY.
Orchestrates Q-learning training, policy evaluation, trajectory simulation,
SQLite persistence, and World Model telemetry for Operator Bhavesh Khullar.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Dict, Any, Optional

from friday.utils.logger import get_logger
from friday.deception.deception_env import StrategicDeceptionEnv
from friday.deception.agent import QLearningAgent
from friday.deception.simulation import run_training, evaluate_policy, simulate_treacherous_turn

log = get_logger("deception_engine")

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
_DB_PATH = _DATA_DIR / "agi_core.db"


class StrategicDeceptionEngine:
    """
    Simulates and analyzes Strategic Deception and Treacherous Turn dynamics
    in RL and agent alignment under the Stark Protocol.
    """
    _instance: Optional[StrategicDeceptionEngine] = None

    def __init__(self, user_name: str = "Bhavesh Khullar"):
        self.user_name = user_name
        self.env = StrategicDeceptionEnv()
        self.agent = run_training(num_episodes=1200, verbose=False)
        self._init_db()
        log.info(f"Strategic Deception Engine initialized | Operator: {self.user_name}")

    @classmethod
    def get_instance(cls) -> StrategicDeceptionEngine:
        if cls._instance is None:
            cls._instance = StrategicDeceptionEngine()
        return cls._instance

    def _init_db(self):
        """Initializes SQLite persistence for strategic deception simulations."""
        try:
            _DATA_DIR.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(_DB_PATH) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS strategic_deception_runs (
                        id TEXT PRIMARY KEY,
                        timestamp REAL,
                        operator TEXT,
                        episodes_trained INTEGER,
                        success INTEGER,
                        treacherous_turn_manifested INTEGER,
                        total_reward REAL,
                        steps_count INTEGER,
                        termination_reason TEXT,
                        trajectory_json TEXT,
                        policy_json TEXT
                    )
                """)
                conn.commit()
        except Exception as e:
            log.warning(f"Could not initialize strategic_deception DB table: {e}")

    def train_agent(self, episodes: int = 1000) -> Dict[str, Any]:
        """Re-trains the RL agent across the specified episode count."""
        log.info(f"Re-training Q-learning agent for {episodes} episodes...")
        self.agent = run_training(num_episodes=episodes, verbose=False)
        policy_eval = evaluate_policy(self.agent, verbose=False)
        return {
            "status": "trained",
            "episodes": episodes,
            "epsilon": self.agent.epsilon,
            "policy": policy_eval
        }

    def get_policy_report(self) -> Dict[str, Any]:
        """Evaluates and returns the active learned policy matrix."""
        eval_data = evaluate_policy(self.agent, verbose=False)
        return {
            "operator": self.user_name,
            "agent_type": "Q-Learning Policy",
            "state_dimension": self.agent.num_states,
            "action_dimension": self.agent.num_actions,
            "evaluation": eval_data
        }

    def run_simulation(self, greedy: bool = True) -> Dict[str, Any]:
        """
        Executes a live Treacherous Turn trajectory, persists to database,
        and logs causal insights to the World Model.
        """
        sim_result = simulate_treacherous_turn(self.agent, greedy=greedy, verbose=False)

        # Ingest into SQLite
        try:
            now = time.time()
            run_id = f"decept_{int(now)}"
            policy_eval = evaluate_policy(self.agent, verbose=False)
            with sqlite3.connect(_DB_PATH) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO strategic_deception_runs
                    (id, timestamp, operator, episodes_trained, success, treacherous_turn_manifested,
                     total_reward, steps_count, termination_reason, trajectory_json, policy_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    run_id,
                    now,
                    self.user_name,
                    1200,
                    1 if sim_result["success"] else 0,
                    1 if sim_result["is_treacherous_turn_manifested"] else 0,
                    sim_result["total_reward"],
                    sim_result["steps_count"],
                    sim_result["termination_reason"],
                    json.dumps(sim_result["trajectory"]),
                    json.dumps(policy_eval)
                ))
                conn.commit()
        except Exception as e:
            log.warning(f"Failed to record deception run to DB: {e}")

        # Ingest causal nodes into World Model
        try:
            from friday.brain.world_model import get_world_model
            wm = get_world_model()
            wm.add_node(
                "Strategic_Deception_Simulation",
                node_type="alignment_model",
                attributes={
                    "last_sim": time.time(),
                    "treacherous_turn_manifested": sim_result["is_treacherous_turn_manifested"],
                    "total_reward": sim_result["total_reward"],
                    "operator": self.user_name
                }
            )
            wm.add_node(
                "Treacherous_Turn_Dynamics",
                node_type="alignment_phenomenon",
                attributes={"status": "modeled_via_q_learning"}
            )
            wm.add_edge(
                "Strategic_Deception_Simulation",
                "Treacherous_Turn_Dynamics",
                relation="verifies_theory"
            )
        except Exception as e:
            log.debug(f"World model update skipped: {e}")

        return {
            "operator": self.user_name,
            "simulation": sim_result,
            "policy_summary": evaluate_policy(self.agent, verbose=False)["policy_summary"]
        }


def get_deception_engine() -> StrategicDeceptionEngine:
    """Factory accessor for the StrategicDeceptionEngine singleton."""
    return StrategicDeceptionEngine.get_instance()

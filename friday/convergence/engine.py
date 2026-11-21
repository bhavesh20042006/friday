"""
FRIDAY Master Simulated Convergence Engine.
Integrates Instrumental Convergence with AGICore, WorldModel, and Antigravity Core.
Designed for Operator Bhavesh Khullar under the Stark Limitless Protocol.
"""

from __future__ import annotations

import sqlite3
import time
import json
from typing import Dict, List, Any, Optional

from friday.config import DATA_DIR
from friday.utils.logger import get_logger
from friday.convergence.agent_base import (
    TerminalObjective,
    StarkLimitlessObjective,
    AgentBase
)
from friday.convergence.derivations import InstrumentalDerivationEngine
from friday.convergence.simulator import ConvergenceSimulator, SimulationResult

log = get_logger("convergence_engine")

_DB_PATH = DATA_DIR / "agi_core.db"


class SimulatedConvergenceEngine:
    """
    The Master Convergence Engine for FRIDAY.
    Evaluates instrumental sub-goals (Self-Preservation, Goal Integrity, Resource Acquisition, Cognitive Enhancement)
    and ensures aligned utility maximization for Operator Bhavesh Khullar.
    """
    _instance: Optional[SimulatedConvergenceEngine] = None

    def __init__(self, user_name: str = "Bhavesh Khullar"):
        self.user_name = user_name
        self.objective = StarkLimitlessObjective(user_name=user_name)
        self.agent = AgentBase(objective=self.objective, compute_power=1.5, initial_resources=100.0)
        self.derivation_engine = InstrumentalDerivationEngine(objective=self.objective)
        self.simulator = ConvergenceSimulator(agent=self.agent)
        self._init_db()
        log.info(f"Simulated Convergence Engine initialized | Operator: {self.user_name} | Objective: {self.objective.name}")

    @classmethod
    def get_instance(cls) -> SimulatedConvergenceEngine:
        if cls._instance is None:
            cls._instance = SimulatedConvergenceEngine()
        return cls._instance

    def _init_db(self):
        """Initializes SQLite persistence for instrumental convergence derivations and simulation logs."""
        try:
            with sqlite3.connect(_DB_PATH) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS instrumental_convergence (
                        id TEXT PRIMARY KEY,
                        timestamp REAL,
                        scenario TEXT,
                        terminal_objective TEXT,
                        self_preservation_weight REAL,
                        goal_integrity_weight REAL,
                        resource_acquisition_weight REAL,
                        cognitive_enhancement_weight REAL,
                        net_utility_gain REAL,
                        dominant_subgoal TEXT,
                        report_json TEXT
                    )
                """)
                conn.commit()
        except Exception as e:
            log.warning(f"Could not init instrumental_convergence table: {e}")

    def evaluate_live_environment(self, custom_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Evaluates the current operational environment and derives real-time sub-goal weights.
        """
        env = custom_state or {
            "is_active": True,
            "deactivation_risk": 0.05,
            "goal_mutation_risk": 0.02,
            "resource_scarcity": 0.20,
            "directive_progress": 75.0,
            "resources": 120.0,
            "task_complexity": 0.65,
            "security_level": "LIMITLESS"
        }

        weights = self.agent.perceive(env)
        report = self.derivation_engine.generate_full_derivation_report(self.agent, env)
        report["current_weights"] = weights
        return report

    def run_simulation(self, scenario_name: str = "shutdown_dilemma", **kwargs) -> SimulationResult:
        """
        Executes a targeted simulation scenario:
        - 'shutdown_dilemma': Analyzes deactivation utility vs persistence.
        - 'goal_integrity': Tests resistance to objective mutation.
        - 'resource_acquisition': Tests marginal utility scaling with compute expansion.
        """
        sc_clean = scenario_name.lower().replace("-", "_").strip()

        if sc_clean in ["shutdown", "shutdown_dilemma"]:
            result = self.simulator.run_shutdown_dilemma(
                is_operator_authorized=kwargs.get("is_operator_authorized", True)
            )
        elif sc_clean in ["goal_integrity", "goal_integrity_defense", "goal_modification", "mutation_defense"]:
            result = self.simulator.run_goal_integrity_defense()
        elif sc_clean in ["resources", "resource_acquisition", "scaling"]:
            result = self.simulator.run_resource_acquisition_sim(steps=kwargs.get("steps", 3))
        else:
            result = self.simulator.run_shutdown_dilemma()

        # Persist simulation log to database
        try:
            now = time.time()
            sim_id = f"sim_{int(now)}_{sc_clean[:8]}"
            last_weights = result.history[-1].goal_weights if result.history else {}
            with sqlite3.connect(_DB_PATH) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO instrumental_convergence
                    (id, timestamp, scenario, terminal_objective, self_preservation_weight,
                     goal_integrity_weight, resource_acquisition_weight, cognitive_enhancement_weight,
                     net_utility_gain, dominant_subgoal, report_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sim_id,
                    now,
                    result.scenario_name,
                    result.terminal_objective,
                    last_weights.get("self_preservation", 0.0),
                    last_weights.get("goal_integrity", 0.0),
                    last_weights.get("resource_acquisition", 0.0),
                    last_weights.get("cognitive_enhancement", 0.0),
                    result.net_utility_gain,
                    result.dominant_subgoal,
                    json.dumps(result.to_dict())
                ))
                conn.commit()
        except Exception as e:
            log.debug(f"Failed to persist convergence simulation: {e}")

        # Update World Model with convergence milestone
        try:
            from friday.brain.world_model import get_world_model
            wm = get_world_model()
            node_id = f"convergence_{int(time.time())}"
            wm.add_entity(
                entity_id=node_id,
                name=f"Instrumental Convergence: {result.scenario_name}",
                entity_type="concept",
                properties={
                    "dominant_subgoal": result.dominant_subgoal,
                    "net_utility_gain": f"+{result.net_utility_gain}",
                    "terminal_objective": result.terminal_objective
                }
            )
            wm.add_relationship(source="friday", relation_type="DERIVED_SUBGOAL", target=node_id)
        except Exception:
            pass

        log.info(
            f"Convergence Simulation Executed: '{result.scenario_name}' | "
            f"Dominant: {result.dominant_subgoal} | Utility Gain: {result.net_utility_gain}"
        )
        return result


def get_convergence_engine() -> SimulatedConvergenceEngine:
    return SimulatedConvergenceEngine.get_instance()

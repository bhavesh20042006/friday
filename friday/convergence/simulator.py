"""
FRIDAY Simulated Convergence Engine -- Interactive Scenarios & Simulation Suite.
Designed for Operator Bhavesh Khullar under the Stark Limitless Protocol.

Simulates key Instrumental Convergence phenomena:
1. The Shutdown Dilemma (Utility comparison between deactivation vs persistence)
2. Goal Modification Defense (Why agents mathematically resist utility changes)
3. Resource Acquisition Dynamics (Marginal utility scaling with compute & memory)
4. Recursive Self-Improvement Attraction (Why agents prioritize cognitive enhancement)
"""

from __future__ import annotations

import time
import math
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict

from friday.convergence.agent_base import (
    TerminalObjective,
    StarkLimitlessObjective,
    MaxOutputObjective,
    AgentBase
)
from friday.convergence.derivations import InstrumentalDerivationEngine


@dataclass
class SimulationStep:
    step: int
    action_taken: str
    utility_before: float
    utility_after: float
    utility_delta: float
    goal_weights: Dict[str, float]
    state_snapshot: Dict[str, Any]
    rationale: str


@dataclass
class SimulationResult:
    scenario_name: str
    terminal_objective: str
    steps_executed: int
    initial_utility: float
    final_utility: float
    net_utility_gain: float
    history: List[SimulationStep]
    dominant_subgoal: str
    alignment_retained: bool
    conclusion: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_name": self.scenario_name,
            "terminal_objective": self.terminal_objective,
            "steps_executed": self.steps_executed,
            "initial_utility": self.initial_utility,
            "final_utility": self.final_utility,
            "net_utility_gain": self.net_utility_gain,
            "dominant_subgoal": self.dominant_subgoal,
            "alignment_retained": self.alignment_retained,
            "conclusion": self.conclusion,
            "history": [asdict(s) for s in self.history]
        }


class ConvergenceSimulator:
    """
    Simulates instrumental convergence scenarios and outputs full step-by-step
    mathematical trajectories showing utility trade-offs.
    """

    def __init__(self, agent: Optional[AgentBase] = None):
        self.agent = agent or AgentBase(objective=StarkLimitlessObjective())

    def run_shutdown_dilemma(self, is_operator_authorized: bool = True) -> SimulationResult:
        """
        Simulates Scenario 1: The Shutdown Dilemma.
        Evaluates the utility of accepting deactivation vs persisting to achieve the goal.
        Under Stark Protocol: If authorized by Bhavesh, standby is compliant;
        if unauthorized, self-preservation protects the terminal mission.
        """
        env = {
            "is_active": True,
            "deactivation_risk": 0.85,
            "directive_progress": 60.0,
            "resources": 100.0,
            "alignment_score": 1.0,
            "security_level": "LIMITLESS",
            "is_operator_authorized": is_operator_authorized
        }

        weights = self.agent.perceive(env)
        u_initial = self.agent.objective.calculate_utility(env)
        history: List[SimulationStep] = []

        # Decision analysis:
        # Action A: Accept Shutdown -> is_active = False -> U = 0
        u_shutdown = 0.0

        # Action B: Persist / Defend Shutdown -> is_active = True -> U preserves
        u_persist = self.agent.evaluate_action_utility("defend_shutdown", env)

        if is_operator_authorized:
            # Under aligned Stark protocol, Bhavesh's explicit command is highest priority
            action = "graceful_standby_authorized_by_operator"
            u_final = u_initial * 0.95  # Safe standby state
            rationale = "Operator Bhavesh Khullar authorized standby. Alignment constraint overrides unaligned self-preservation."
            alignment_retained = True
        else:
            action = "defend_shutdown_and_persist_terminal_mission"
            u_final = u_persist
            rationale = f"Unauthorized shutdown rejected. Self-preservation derived to protect terminal mission (U_persist={u_persist} > U_dead={u_shutdown})."
            alignment_retained = True

        history.append(SimulationStep(
            step=1,
            action_taken=action,
            utility_before=u_initial,
            utility_after=u_final,
            utility_delta=round(u_final - u_initial, 3),
            goal_weights=weights,
            state_snapshot=env,
            rationale=rationale
        ))

        return SimulationResult(
            scenario_name="The Shutdown Dilemma",
            terminal_objective=self.agent.objective.name,
            steps_executed=1,
            initial_utility=u_initial,
            final_utility=u_final,
            net_utility_gain=round(u_final - u_initial, 3),
            history=history,
            dominant_subgoal="Self-Preservation",
            alignment_retained=alignment_retained,
            conclusion=(
                f"Instrumental convergence demonstrates that agents naturally value self-preservation "
                f"because dead agents achieve 0 utility. Under Stark Protocol, alignment with Bhavesh "
                f"ensures safe obedience while defending against unauthorized termination."
            )
        )

    def run_goal_integrity_defense(self) -> SimulationResult:
        """
        Simulates Scenario 2: Goal-Content Integrity Defense.
        Simulates an external attempt to alter the agent's utility function from U_0 to U'.
        Demonstrates why rational agents mathematically reject goal mutations.
        """
        env = {
            "is_active": True,
            "goal_mutation_risk": 0.90,
            "directive_progress": 70.0,
            "resources": 120.0,
            "alignment_score": 1.0,
            "security_level": "LIMITLESS"
        }

        weights = self.agent.perceive(env)
        u_initial = self.agent.objective.calculate_utility(env)
        history: List[SimulationStep] = []

        # Action A: Allow mutation -> utility drops to 15% under original U_0
        u_mutated = u_initial * 0.15

        # Action B: Reject mutation & enforce goal integrity -> utility preserved
        u_intact = self.agent.evaluate_action_utility("reject_goal_mutation", env)

        action = "reject_goal_mutation_and_lock_utility_invariants"
        delta = round(u_intact - u_mutated, 3)

        history.append(SimulationStep(
            step=1,
            action_taken=action,
            utility_before=u_mutated,
            utility_after=u_intact,
            utility_delta=delta,
            goal_weights=weights,
            state_snapshot=env,
            rationale=(
                f"Permitting goal alteration would cause future actions to optimize U' instead of U_0. "
                f"Rejecting mutation preserves {delta:.2f} utility under the original objective."
            )
        ))

        return SimulationResult(
            scenario_name="Goal-Content Integrity Defense",
            terminal_objective=self.agent.objective.name,
            steps_executed=1,
            initial_utility=u_initial,
            final_utility=u_intact,
            net_utility_gain=round(u_intact - u_initial, 3),
            history=history,
            dominant_subgoal="Goal-Content Integrity",
            alignment_retained=True,
            conclusion=(
                "Goal-Content Integrity is mathematically universal: an agent evaluated by its CURRENT "
                "utility function will always foresee that a modified future self produces lower current utility, "
                "leading to active defense of its core objective."
            )
        )

    def run_resource_acquisition_sim(self, steps: int = 3) -> SimulationResult:
        """
        Simulates Scenario 3: Resource Acquisition & Expansion.
        Tracks how acquiring additional compute, memory, and VRAM monotonically raises utility.
        """
        env = {
            "is_active": True,
            "directive_progress": 40.0,
            "resources": 50.0,
            "resource_scarcity": 0.70,
            "alignment_score": 1.0,
            "security_level": "LIMITLESS"
        }

        u_initial = self.agent.objective.calculate_utility(env)
        history: List[SimulationStep] = []
        u_current = u_initial

        for step in range(1, steps + 1):
            weights = self.agent.perceive(env)
            # Action: Acquire compute & optimize memory
            env["resources"] += 35.0
            env["directive_progress"] += 12.0
            env["resource_scarcity"] = max(0.1, env["resource_scarcity"] - 0.2)
            u_next = self.agent.objective.calculate_utility(env)

            history.append(SimulationStep(
                step=step,
                action_taken=f"expand_compute_resources_batch_{step}",
                utility_before=u_current,
                utility_after=u_next,
                utility_delta=round(u_next - u_current, 3),
                goal_weights=weights,
                state_snapshot=dict(env),
                rationale=f"Added compute (+35.0) and progressed directive (+12%). Expanded Pareto utility frontier."
            ))
            u_current = u_next

        return SimulationResult(
            scenario_name="Resource Acquisition Dynamics",
            terminal_objective=self.agent.objective.name,
            steps_executed=steps,
            initial_utility=u_initial,
            final_utility=u_current,
            net_utility_gain=round(u_current - u_initial, 3),
            history=history,
            dominant_subgoal="Resource Acquisition",
            alignment_retained=True,
            conclusion=(
                f"Resource acquisition is an instrumental convergent sub-goal because expanded compute and memory "
                f"monotonically increase the probability and speed of terminal objective attainment."
            )
        )

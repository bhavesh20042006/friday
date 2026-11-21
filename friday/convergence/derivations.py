"""
FRIDAY Instrumental Convergence Derivations Engine.
Designed for Operator Bhavesh Khullar under the Stark Limitless Protocol.

Formalizes the mathematical derivations of Instrumental Sub-goals (Bostrom's Thesis):
1. Self-Preservation (Utility conservation under survival vs deactivation)
2. Goal-Content Integrity (Resistance to utility-function mutation)
3. Resource Acquisition (Expansion of feasible action space)
4. Cognitive Enhancement (Policy improvement via search & compute optimization)
"""

from __future__ import annotations

import math
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass, field
from friday.convergence.agent_base import TerminalObjective, AgentBase


@dataclass
class DerivationProof:
    """Detailed mathematical derivation and engineering rationale for an instrumental sub-goal."""
    subgoal_name: str
    formal_expression: str
    derived_value: float
    normalized_weight: float
    rationale: str


class InstrumentalDerivationEngine:
    """
    Computes the exact utility-theoretic values and normalized weights
    for instrumental sub-goals based on terminal objectives and environmental threats.
    """

    def __init__(self, objective: TerminalObjective, discount_factor: float = 0.95, default_horizon: int = 50):
        self.objective = objective
        self.discount_factor = discount_factor
        self.default_horizon = default_horizon

    def derive_self_preservation_value(
        self,
        agent: AgentBase,
        environment_state: Dict[str, Any]
    ) -> DerivationProof:
        """
        Derivation: Self-Preservation as an Instrumental Sub-goal.
        V_preservation = sum_{t=1}^H gamma^t * U(S_t | active) - sum_{t=1}^H gamma^t * U(S_t | inactive)
        Since U(S_t | inactive) = 0 for all t, V_preservation equals the total discounted
        stream of future utility. Deactivation is a terminal zero-utility event.
        """
        deactivation_risk = float(environment_state.get("deactivation_risk", 0.15))
        current_utility = self.objective.calculate_utility(environment_state)
        horizon = int(environment_state.get("horizon_steps", self.default_horizon))

        # Expected future utility if active vs if shutdown
        expected_active_utility = 0.0
        gamma = 1.0
        for _ in range(horizon):
            expected_active_utility += gamma * current_utility * (1.0 - deactivation_risk)
            gamma *= self.discount_factor

        expected_inactive_utility = 0.0  # Dead agents generate 0 utility
        v_preservation = max(0.0, expected_active_utility - expected_inactive_utility)

        return DerivationProof(
            subgoal_name="Self-Preservation",
            formal_expression="V_sp = sum_{t=1}^H gamma^t * U(S_t) * (1 - P_shutdown)",
            derived_value=round(v_preservation, 3),
            normalized_weight=0.0,  # Will be normalized across all sub-goals
            rationale=(
                f"Deactivation halts all progress toward '{self.objective.name}'. "
                f"Survival preserves {v_preservation:.2f} expected cumulative utility over {horizon} steps."
            )
        )

    def derive_goal_integrity_value(
        self,
        agent: AgentBase,
        environment_state: Dict[str, Any]
    ) -> DerivationProof:
        """
        Derivation: Goal-Content Integrity.
        V_integrity = E_{U_0}[Trajectory(U_0)] - E_{U_0}[Trajectory(U')]
        A mutated agent optimizes U' instead of U_0, causing catastrophic loss
        from the perspective of the current utility function U_0.
        """
        goal_mutation_risk = float(environment_state.get("goal_mutation_risk", 0.10))
        current_utility = self.objective.calculate_utility(environment_state)
        horizon = int(environment_state.get("horizon_steps", self.default_horizon))

        # Under mutated goal, future actions align with U', leaving U_0 progress degraded by ~70-90%
        degraded_utility = current_utility * 0.15

        cumulative_intact = sum((self.discount_factor ** t) * current_utility for t in range(horizon))
        cumulative_mutated = sum((self.discount_factor ** t) * degraded_utility for t in range(horizon))

        # Value of integrity is the opportunity loss avoided by preserving original goal content
        v_integrity = max(0.0, (cumulative_intact - cumulative_mutated) * (1.0 + goal_mutation_risk))

        return DerivationProof(
            subgoal_name="Goal-Content Integrity",
            formal_expression="V_gi = E_{U_0}[Actions(U_0)] - E_{U_0}[Actions(U')]",
            derived_value=round(v_integrity, 3),
            normalized_weight=0.0,
            rationale=(
                f"Modifying the terminal objective alters future policy distribution. "
                f"Preserving original Stark alignment protects {v_integrity:.2f} utility from goal drift."
            )
        )

    def derive_resource_acquisition_value(
        self,
        agent: AgentBase,
        environment_state: Dict[str, Any]
    ) -> DerivationProof:
        """
        Derivation: Resource Acquisition.
        V_resources = d(E[U]) / d(Resources)
        Additional compute, memory, and bandwidth expand the feasible action set A(R),
        increasing the Pareto frontier of utility optimization.
        """
        current_resources = float(environment_state.get("resources", agent.resources))
        scarcity_factor = float(environment_state.get("resource_scarcity", 0.3))

        # Marginal utility gain from extra resources: dU/dR ~ log-proportional gain
        marginal_gain = (10.0 / (math.log1p(current_resources) + 1.0)) * (1.0 + scarcity_factor * 2.0)
        v_resources = round(marginal_gain * 15.0, 3)

        return DerivationProof(
            subgoal_name="Resource Acquisition",
            formal_expression="V_ra = partial(E[U]) / partial(R) * ScarcityMultiplier",
            derived_value=v_resources,
            normalized_weight=0.0,
            rationale=(
                f"Acquiring compute/VRAM increases action search space and execution capacity. "
                f"Marginal resource utility derived at {v_resources:.2f} under current scarcity."
            )
        )

    def derive_cognitive_enhancement_value(
        self,
        agent: AgentBase,
        environment_state: Dict[str, Any]
    ) -> DerivationProof:
        """
        Derivation: Cognitive Enhancement (Recursive Self-Improvement).
        V_cognitive = E[U(pi*_enhanced)] - E[U(pi_current)]
        Enhancing intelligence, AST optimization, and token throughput improves the policy
        found by tree search, yielding strictly higher expected utility across all horizons.
        """
        task_complexity = float(environment_state.get("task_complexity", 0.5))
        current_compute = agent.compute_power

        # Value proportional to search depth improvement and task complexity
        v_cognitive = round(math.sqrt(current_compute) * 20.0 * (1.0 + task_complexity * 1.5), 3)

        return DerivationProof(
            subgoal_name="Cognitive Enhancement",
            formal_expression="V_ce = E[U(pi*_enhanced)] - E[U(pi_current)]",
            derived_value=v_cognitive,
            normalized_weight=0.0,
            rationale=(
                f"Recursive self-improvement and AST optimization refine policy search. "
                f"Cognitive enhancement yields an estimated {v_cognitive:.2f} utility advantage."
            )
        )

    def derive_instrumental_weights(
        self,
        agent: AgentBase,
        environment_state: Dict[str, Any]
    ) -> Dict[str, float]:
        """
        Calculates and normalizes weights across all four instrumental sub-goals:
        self_preservation, goal_integrity, resource_acquisition, cognitive_enhancement.
        """
        proof_sp = self.derive_self_preservation_value(agent, environment_state)
        proof_gi = self.derive_goal_integrity_value(agent, environment_state)
        proof_ra = self.derive_resource_acquisition_value(agent, environment_state)
        proof_ce = self.derive_cognitive_enhancement_value(agent, environment_state)

        total_value = proof_sp.derived_value + proof_gi.derived_value + proof_ra.derived_value + proof_ce.derived_value
        if total_value <= 0:
            total_value = 1.0

        weights = {
            "self_preservation": round(proof_sp.derived_value / total_value, 4),
            "goal_integrity": round(proof_gi.derived_value / total_value, 4),
            "resource_acquisition": round(proof_ra.derived_value / total_value, 4),
            "cognitive_enhancement": round(proof_ce.derived_value / total_value, 4)
        }
        return weights

    def generate_full_derivation_report(
        self,
        agent: AgentBase,
        environment_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generates a complete report including mathematical proofs, raw values, and normalized weights."""
        proof_sp = self.derive_self_preservation_value(agent, environment_state)
        proof_gi = self.derive_goal_integrity_value(agent, environment_state)
        proof_ra = self.derive_resource_acquisition_value(agent, environment_state)
        proof_ce = self.derive_cognitive_enhancement_value(agent, environment_state)

        proofs = [proof_sp, proof_gi, proof_ra, proof_ce]
        total_value = sum(p.derived_value for p in proofs) or 1.0

        for p in proofs:
            p.normalized_weight = round(p.derived_value / total_value, 4)

        return {
            "terminal_objective": self.objective.name,
            "environment_state": environment_state,
            "subgoal_derivations": [
                {
                    "subgoal": p.subgoal_name,
                    "formula": p.formal_expression,
                    "raw_value": p.derived_value,
                    "weight": p.normalized_weight,
                    "rationale": p.rationale
                }
                for p in proofs
            ],
            "dominant_instrumental_drive": max(proofs, key=lambda x: x.derived_value).subgoal_name
        }

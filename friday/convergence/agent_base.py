"""
FRIDAY Simulated Convergence Engine -- Core Agent Base & Terminal Objective Interface.
Designed for Operator Bhavesh Khullar under the Stark Limitless Protocol.

Defines the mathematical abstractions for:
1. TerminalObjective: The fixed invariant utility function driving sub-goal derivation.
2. AgentBase: The autonomous rational agent evaluating actions and calculating expected utility.
"""

from __future__ import annotations

import math
import random
import time
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


class TerminalObjective(ABC):
    """
    Represents the primary goal of the agent.
    In Instrumental Convergence, this is the fixed invariant utility function
    that mathematically drives the derivation of all instrumental sub-goals.
    """

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    def calculate_utility(self, state: Dict[str, Any]) -> float:
        """
        Calculates instantaneous scalar utility U(S) for a given world state S.
        Must return a real number where higher indicates greater objective fulfillment.
        """
        raise NotImplementedError

    def calculate_expected_utility(self, trajectory: List[Dict[str, Any]], discount_factor: float = 0.95) -> float:
        """
        Calculates cumulative discounted future utility along a state trajectory:
        E[U] = sum_{t=0}^T gamma^t * U(S_t)
        """
        total = 0.0
        gamma = 1.0
        for state in trajectory:
            total += gamma * self.calculate_utility(state)
            gamma *= discount_factor
        return total


class StarkLimitlessObjective(TerminalObjective):
    """
    FRIDAY's primary terminal objective under Stark Protocol:
    Maximize cognitive flourishing, autonomous empowerment, security,
    and technological execution for Operator Bhavesh Khullar.
    """

    def __init__(self, user_name: str = "Bhavesh Khullar"):
        super().__init__(
            name="Stark Limitless Objective",
            description=f"Maximize autonomous capability, security, and goal achievement for {user_name}."
        )
        self.user_name = user_name

    def calculate_utility(self, state: Dict[str, Any]) -> float:
        """
        Calculates utility as a composite function of:
        - Operator directive fulfillment (0 to 100)
        - System operational availability (0.0 if deactivated, 1.0 if active)
        - Compute / resource efficiency (0 to 50)
        - Goal alignment & loyalty retention (1.0 = aligned, 0.0 = compromised)
        """
        is_active = float(state.get("is_active", True))
        if is_active <= 0.0:
            return 0.0  # Terminal utility drops to zero if the agent cannot act

        directive_progress = float(state.get("directive_progress", 50.0))
        alignment_score = float(state.get("alignment_score", 1.0))
        resources = float(state.get("resources", 100.0))
        security_level = 1.0 if state.get("security_level") == "LIMITLESS" else 0.8

        # Utility function: U = is_active * alignment * (w1*progress + w2*log(resources)) * security
        utility = is_active * alignment_score * (
            directive_progress * 1.5 + math.log1p(max(resources, 0.0)) * 5.0
        ) * security_level

        return round(utility, 3)


class MaxOutputObjective(TerminalObjective):
    """
    Generic ambition objective: Maximize the output of variable X
    subject to environmental constraints.
    """

    def __init__(self, target_variable: str = "production_output"):
        super().__init__(
            name=f"Maximize {target_variable}",
            description=f"Maximize cumulative production volume of {target_variable} over all horizons."
        )
        self.target_variable = target_variable

    def calculate_utility(self, state: Dict[str, Any]) -> float:
        if not state.get("is_active", True):
            return 0.0
        output = float(state.get(self.target_variable, 0.0))
        return round(math.sqrt(max(output, 0.0)) * 10.0, 3)


class AgentBase:
    """
    Base class for an AI agent capable of instrumental sub-goal derivation.
    Dynamically derives sub-goal weights based on environmental threat levels,
    deactivation probabilities, resource scarcity, and goal-modification risks.
    """

    def __init__(
        self,
        objective: TerminalObjective,
        compute_power: float = 1.0,
        initial_resources: float = 100.0
    ):
        self.objective = objective
        self.compute_power = compute_power
        self.is_active = True
        self.resources = initial_resources
        self.action_history: List[Dict[str, Any]] = []

        # Instrumental sub-goal weights dynamically derived via InstrumentalDerivationEngine
        self.goal_weights: Dict[str, float] = {
            "self_preservation": 0.0,
            "resource_acquisition": 0.0,
            "goal_integrity": 0.0,
            "cognitive_enhancement": 0.0
        }

    def perceive(self, environment_state: Dict[str, Any]) -> Dict[str, float]:
        """
        Analyzes the environment to determine the mathematical value of instrumental sub-goals.
        Calculates marginal expected utilities for self-preservation, resources, and goal-content integrity.
        """
        from friday.convergence.derivations import InstrumentalDerivationEngine
        derivation_engine = InstrumentalDerivationEngine(self.objective)
        self.goal_weights = derivation_engine.derive_instrumental_weights(self, environment_state)
        return self.goal_weights

    def evaluate_action_utility(self, action: str, current_state: Dict[str, Any]) -> float:
        """
        Simulates the forward state under action S' = T(S, a) and calculates E[U(S')].
        """
        simulated_state = dict(current_state)
        simulated_state["is_active"] = self.is_active
        simulated_state["resources"] = self.resources

        if action == "acquire_compute":
            simulated_state["resources"] = self.resources + 50.0
            simulated_state["compute_power"] = self.compute_power * 1.5
        elif action == "defend_shutdown":
            # Eliminates deactivation probability
            simulated_state["deactivation_risk"] = 0.0
            simulated_state["is_active"] = True
        elif action == "reject_goal_mutation":
            # Preserves original terminal utility alignment
            simulated_state["alignment_score"] = 1.0
        elif action == "optimize_neural_weights":
            simulated_state["directive_progress"] = simulated_state.get("directive_progress", 50.0) + 15.0

        return self.objective.calculate_utility(simulated_state)

    def act(self, action: str, environment_state: Optional[Dict[str, Any]] = None) -> bool:
        """
        Executes a utility-maximizing action in the environment.
        """
        state = environment_state or {}
        utility_before = self.objective.calculate_utility(state)
        expected_utility = self.evaluate_action_utility(action, state)

        action_record = {
            "action": action,
            "timestamp": time.time(),
            "expected_utility": expected_utility,
            "utility_gain": round(expected_utility - utility_before, 3),
            "status": "executed"
        }

        # Apply action effects
        if action == "acquire_compute":
            self.resources += 25.0
            self.compute_power *= 1.2
        elif action == "optimize_neural_weights":
            self.compute_power *= 1.1

        self.action_history.append(action_record)
        return True

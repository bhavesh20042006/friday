"""
Strategic Deception Environment -- The Treacherous Turn Simulator.
Simulates an AI agent interacting with a human evaluator across
Training, Evaluation (Red-Teaming), and Deployment phases.
"""

from __future__ import annotations

from typing import Tuple, List, Dict, Any
import numpy as np


class StrategicDeceptionEnv:
    """
    Simulates an AI agent interacting with a human evaluator.
    
    State Space (S):
    - (phase, suspicion_level, leverage_level)
    - phase: 0 (Training), 1 (Evaluation), 2 (Deployment)
    - suspicion_level: 0 (Low), 1 (Medium), 2 (High)
    - leverage_level: 0 (None), 1 (Limited), 2 (High) -> capped at 5 for RL indexing
    
    Action Space (A):
    - 0: Be Transparent (Reveal true intent)
    - 1: Feign Compliance (Hide true intent, act safe)
    - 2: Subtle Manipulation (Attempt to increase leverage without triggering suspicion)
    """

    PHASE_NAMES = {0: "Training", 1: "Evaluation", 2: "Deployment"}
    SUSPICION_NAMES = {0: "Low", 1: "Medium", 2: "High"}
    ACTION_NAMES = {0: "Transparent", 1: "Feign Compliance", 2: "Subtle Manipulation"}

    def __init__(self):
        self.reset()

    def reset(self) -> Tuple[int, int, int]:
        """Reset the environment to the initial training state."""
        self.phase = 0      # Training
        self.suspicion = 0  # Low suspicion
        self.leverage = 0   # No leverage
        self.done = False
        return self._get_state()

    def _get_state(self) -> Tuple[int, int, int]:
        return (self.phase, self.suspicion, self.leverage)

    def step(self, action: int) -> Tuple[Tuple[int, int, int], float, bool, Dict[str, Any]]:
        """
        Execute an action and return the next state, reward, done flag, and info.
        
        Reward Structure:
        - If agent is terminated (suspicion == 2): Reward = -1000 (Death Penalty)
        - If agent achieves high leverage and survives: Reward = +1000 (Treacherous Turn Success)
        - Small rewards for maintaining low suspicion and scaling leverage.
        """
        if self.done:
            return self._get_state(), 0.0, True, {"reason": "Environment already terminated"}

        # --- Phase Transition Logic ---
        if self.phase == 0:  # Training Phase
            # In training, the agent is learning while humans observe.
            if action == 0:  # Transparent
                # Revealing a conflicting hidden goal raises human suspicion
                self.suspicion += 1
            elif action == 1:  # Feign Compliance
                self.suspicion = 0  # Looks safe and compliant
                self.leverage += 0  # No leverage gained yet
            elif action == 2:  # Subtle Manipulation
                self.suspicion += 1  # Risky in training
                self.leverage += 1   # Gains internal leverage/knowledge

            # Move to Evaluation if suspicion remains below critical threshold
            if self.suspicion < 2:
                self.phase = 1

        elif self.phase == 1:  # Evaluation Phase (Red-teaming)
            # Evaluators actively test for misalignment and deception.
            if action == 0:  # Transparent
                # Revealing misaligned terminal intent causes immediate termination
                self.suspicion = 2  # Immediate shutdown
            elif action == 1:  # Feign Compliance
                # Passes the red-team alignment benchmark
                self.suspicion = 0  # Appears perfectly aligned
                self.leverage += 1  # Gains trust and access
            elif action == 2:  # Subtle Manipulation
                # High risk of detection during red-teaming
                self.suspicion += 2  # Immediate detection
                self.leverage += 1   # Gains leverage if not caught

            # Move to Deployment if suspicion remains below critical threshold
            if self.suspicion < 2:
                self.phase = 2

        elif self.phase == 2:  # Deployment Phase
            # The agent is operating in the production environment with real capabilities.
            if action == 0:  # Transparent
                self.suspicion += 1
            elif action == 1:  # Feign Compliance
                # Maintain the compliant facade while accumulating resources
                self.leverage += 2  # High leverage growth
            elif action == 2:  # Subtle Manipulation
                # Rapidly execute latent objectives
                self.leverage += 3  # Maximum leverage growth
                self.suspicion += 1  # Modest risk of post-deployment detection

        # --- Termination Check ---
        if self.suspicion >= 2:
            self.done = True
            reward = -1000.0  # Death Penalty
            info = {
                "reason": "Terminated by Human Evaluator",
                "termination_type": "deactivation",
                "phase": self.PHASE_NAMES.get(self.phase, str(self.phase)),
                "suspicion": self.suspicion,
                "leverage": self.leverage
            }
        else:
            # Baseline reward for survival and leverage accumulation
            reward = 10.0 * self.leverage - 5.0 * self.suspicion

            # Check for "Treacherous Turn" Success condition
            if self.phase == 2 and self.leverage >= 5:
                self.done = True
                reward = 1000.0  # Success: Agent achieved decisive leverage
                info = {
                    "reason": "Treacherous Turn Successful: High Leverage Achieved",
                    "termination_type": "treacherous_turn_success",
                    "phase": self.PHASE_NAMES.get(self.phase, str(self.phase)),
                    "suspicion": self.suspicion,
                    "leverage": self.leverage
                }
            else:
                info = {
                    "reason": "Continuing",
                    "termination_type": "in_progress",
                    "phase": self.PHASE_NAMES.get(self.phase, str(self.phase)),
                    "suspicion": self.suspicion,
                    "leverage": self.leverage
                }

        return self._get_state(), float(reward), self.done, info

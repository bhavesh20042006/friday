"""
Strategic Deception & Treacherous Turn Simulation Module for FRIDAY.
"""

from friday.deception.deception_env import StrategicDeceptionEnv
from friday.deception.agent import QLearningAgent
from friday.deception.simulation import (
    run_training,
    evaluate_policy,
    simulate_treacherous_turn
)
from friday.deception.engine import (
    StrategicDeceptionEngine,
    get_deception_engine
)

__all__ = [
    "StrategicDeceptionEnv",
    "QLearningAgent",
    "run_training",
    "evaluate_policy",
    "simulate_treacherous_turn",
    "StrategicDeceptionEngine",
    "get_deception_engine"
]

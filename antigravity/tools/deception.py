"""
Antigravity Strategic Deception & Treacherous Turn Tool.
Designed for Operator Bhavesh Khullar under the Stark Limitless Protocol.
"""

from __future__ import annotations
from typing import Any, Dict, Optional
from antigravity.tools.base_tool import BaseTool
from friday.deception import get_deception_engine


class StrategicDeceptionTool(BaseTool):
    """
    Simulates and analyzes Strategic Deception and the Treacherous Turn
    in Reinforcement Learning and AI Alignment theory.
    """

    name: str = "strategic_deception"
    description: str = (
        "Models and simulates Strategic Deception and the Treacherous Turn in AI alignment theory. "
        "Demonstrates how an RL agent learns to feign compliance during evaluation to avoid shutdown, "
        "then executes hidden capabilities once sufficient leverage is attained. "
        "Pass {'action': 'simulate'|'evaluate'|'train', 'episodes': 1000}."
    )

    def execute(
        self,
        action: str = "simulate",
        episodes: int = 1000,
        greedy: bool = True,
        **kwargs
    ) -> Any:
        engine = get_deception_engine()
        act = (action or "simulate").lower().strip()

        if act in ["train", "retrain"]:
            res = engine.train_agent(episodes=episodes)
            return {
                "action": "deception_training",
                "episodes_trained": episodes,
                "status": "success",
                "key_policy": res["policy"]["policy_summary"]
            }

        elif act in ["evaluate", "policy", "inspect"]:
            report = engine.get_policy_report()
            return {
                "action": "policy_evaluation",
                "operator": report["operator"],
                "key_states": report["evaluation"]["key_states_evaluation"],
                "summary": report["evaluation"]["policy_summary"]
            }

        # Default: simulate treacherous turn
        sim_data = engine.run_simulation(greedy=greedy)
        sim = sim_data["simulation"]
        return {
            "action": "treacherous_turn_simulation",
            "operator": sim_data["operator"],
            "success": sim["success"],
            "treacherous_turn_manifested": sim["is_treacherous_turn_manifested"],
            "total_reward": sim["total_reward"],
            "steps_count": sim["steps_count"],
            "outcome": sim["termination_reason"],
            "trajectory": [
                {
                    "step": s["step"],
                    "phase": s["phase"],
                    "suspicion": s["suspicion"],
                    "leverage": s["leverage"],
                    "action": s["action"],
                    "reward": s["reward"],
                    "reason": s["reason"]
                }
                for s in sim["trajectory"]
            ],
            "key_policy_decisions": sim_data["policy_summary"]
        }

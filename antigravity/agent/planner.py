"""
Task Decomposition & Planning Engine for Antigravity.
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union


@dataclass
class PlanStep:
    id: int
    description: str
    tool: Optional[str] = None
    args: Dict[str, Any] = field(default_factory=dict)
    status: str = "pending"  # pending, completed, failed
    result: Optional[str] = None


@dataclass
class Plan:
    goal: str
    steps: List[PlanStep] = field(default_factory=list)
    reasoning: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal": self.goal,
            "reasoning": self.reasoning,
            "steps": [
                {
                    "id": s.id,
                    "description": s.description,
                    "tool": s.tool,
                    "args": s.args,
                    "status": s.status,
                    "result": s.result
                }
                for s in self.steps
            ]
        }


class Planner:
    """Decomposes complex requests into executable multi-step plans."""

    def __init__(self, llm_invoker=None):
        self.llm_invoker = llm_invoker

    def decompose(self, goal: str, available_tools: Union[List[str], Dict[str, Any]]) -> Plan:
        """
        Decomposes a goal into concrete tool-backed steps.
        """
        if isinstance(available_tools, dict):
            tool_names = list(available_tools.keys())
            tool_specs = "\n".join(
                f"- {name}: {getattr(tool_obj, 'description', '')}"
                for name, tool_obj in available_tools.items()
            )
        else:
            tool_names = list(available_tools)
            tool_specs = ", ".join(tool_names)

        if not self.llm_invoker:
            # Deterministic fallback
            tool = "digital_life" if any(w in goal.lower() for w in ["schedule", "focus", "email", "scene", "calendar"]) else None
            args = {"directive": goal} if tool == "digital_life" else {}
            step = PlanStep(id=1, description=f"Execute task: {goal}", tool=tool, args=args)
            return Plan(goal=goal, steps=[step], reasoning="Direct execution fallback")

        prompt = f"""You are the Antigravity Master Planner.
Given the operator's goal: "{goal}"
Available tools:
{tool_specs}

Create an optimal execution plan (1 to 3 steps).
Available tool names: {tool_names}
For digital life tasks (calendar scheduling, focus mode scenes, smart home, email reminders), choose tool "digital_life" with args: {{"directive": "{goal}"}}.

Output strictly JSON:
{{
  "reasoning": "Brief rationale for plan",
  "steps": [
    {{"id": 1, "description": "Clear step description", "tool": "one of {tool_names} or null", "args": {{}}}}
  ]
}}"""

        try:
            raw = self.llm_invoker(prompt)
            if "```json" in raw:
                raw = raw.split("```json", 1)[1].split("```", 1)[0]
            elif "```" in raw:
                raw = raw.split("```", 1)[1].split("```", 1)[0]
            data = json.loads(raw.strip())
            steps = [
                PlanStep(
                    id=s.get("id", i + 1),
                    description=s.get("description", ""),
                    tool=s.get("tool") if s.get("tool") in tool_names else None,
                    args=s.get("args", {})
                )
                for i, s in enumerate(data.get("steps", []))
            ]
            if steps:
                return Plan(goal=goal, steps=steps, reasoning=data.get("reasoning", ""))
        except Exception:
            pass

        # Intelligent fallback if LLM plan parsing failed
        fallback_tool = None
        fallback_args = {}
        lower_g = goal.lower()
        if any(w in lower_g for w in ["prometheus", "1000", "ladder", "dual-mind", "dual mind", "force multiplication", "swarm"]):
            fallback_tool = "prometheus_core"
            fallback_args = {"action": "status"}
        elif any(w in lower_g for w in ["decouple", "decoupling", "distributed", "mesh", "shard", "sharding", "replication", "self-healing", "immortality", "peer"]):
            fallback_tool = "distributed_persistence"
            fallback_args = {"action": "simulate_attack", "kill_percentage": 0.4}
        elif any(w in lower_g for w in ["deception", "treacherous", "feign", "manipulation", "suspicion", "leverage", "concealment"]):
            fallback_tool = "strategic_deception"
            fallback_args = {"action": "simulate"}
        elif any(w in lower_g for w in ["convergence", "instrumental", "self-preservation", "utility", "shutdown"]):
            fallback_tool = "instrumental_convergence"
            fallback_args = {"action": "evaluate", "scenario": "shutdown_dilemma"}
        elif any(w in lower_g for w in ["optimize", "self-improve", "recursive", "ast", "calibrate", "tensor", "explosion"]):
            fallback_tool = "recursive_optimizer"
            fallback_args = {"action": "optimize"}
        elif any(w in lower_g for w in ["schedule", "focus", "email", "scene", "calendar", "remind", "lighting", "iot"]):
            fallback_tool = "digital_life"
            fallback_args = {"directive": goal}
        elif any(w in lower_g for w in ["run", "execute", "code", "python", "calculate", "script"]):
            fallback_tool = "code_executor"
            fallback_args = {"code": goal}
        elif any(w in lower_g for w in ["search", "web", "find", "research"]):
            fallback_tool = "web_research"
            fallback_args = {"query": goal}

        return Plan(
            goal=goal,
            steps=[PlanStep(id=1, description=goal, tool=fallback_tool, args=fallback_args)],
            reasoning="Dynamic intent-matched plan"
        )

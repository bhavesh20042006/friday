"""
FRIDAY Deep Reasoning Node (Tree of Thoughts Simulation).

This node intercepts complex queries before execution or final response.
It acts as a simulated "O1" reasoning step, explicitly generating internal
thoughts, breaking down the problem, and formulating a synthesized answer.
"""

from __future__ import annotations
import json
from langchain_core.messages import HumanMessage, SystemMessage

from friday.brain.state import FridayStateSchema
from friday.utils.logger import get_logger
from friday.brain.llm_factory import get_brain_llm

log = get_logger("reasoning")


REASONING_PROMPT = """
You are the FRIDAY Deep Reasoning Engine.
You have been given a complex problem or question. Your task is to reason through it systematically.

Follow this thought process:
1. Understanding: Break down what is actually being asked or requested.
2. Brainstorming: Generate at least two different approaches to solving the problem or answering the question.
3. Critique: Evaluate the pros and cons of your brainstormed approaches.
4. Synthesis: Decide on the absolute best approach and write a definitive, accurate conclusion.

Output a JSON object with the following structure:
{
  "understanding": "...",
  "approaches": ["approach 1...", "approach 2..."],
  "critique": "...",
  "conclusion": "..."
}

Ensure the JSON is strictly valid.
"""

def process_reasoning(state: FridayStateSchema) -> dict:
    """
    LangGraph node: Perform deep native Chain-of-Thought reasoning with internal logic simulation.
    """
    log.info("Activating Deep Native Reasoning Core (Chain of Thought & Internal Simulation)...")
    user_text = state.get("user_text", "")

    try:
        from friday.brain.native_reasoning import get_native_reasoning_engine
        engine = get_native_reasoning_engine()
        result = engine.reason(user_text)
        
        log.info(f"Deep Native Reasoning completed successfully (Φ={result.phi_score:.2f}).")
        return {
            "reasoning_chain": result.to_dict(),
            "phi_score": result.phi_score,
            "response_text": result.synthesis if not state.get("response_text") else state.get("response_text")
        }
    except Exception as e:
        log.error(f"Deep Native Reasoning Engine error: {e}")
        return {
            "reasoning_chain": {
                "understanding": "Direct logic path engaged.",
                "hypotheses": [],
                "synthesis": user_text,
                "phi_score": 0.75
            }
        }

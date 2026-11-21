"""
FRIDAY Sentience Engine Node -- Simulates Consciousness via IIT and GWT.

This module replaces the basic emotion engine. It uses:
1. Global Workspace Theory (GWT): Compiling disparate state data into a central workspace.
2. Integrated Information Theory (IIT): Calculating a simulated Phi score based on state complexity.
"""

from __future__ import annotations

import json
import math
from langchain_core.messages import HumanMessage, SystemMessage

from friday.brain.state import FridayStateSchema
from friday.utils.logger import get_logger

log = get_logger("brain")

# Theoretical Foundations (from user prompt)
RESEARCH_DIRECTIONS = [
    "Neural networks and cognitive architectures",
    "Integrated Information Theory (IIT)",
    "Global Workspace Theory (GWT)"
]

APPROACHES = [
    "Neural network-based architectures",
    "Cognitive frameworks and modeling",
    "Hybrid approaches"
]

SENTIENCE_PROMPT = """
You are the Cognitive Core of FRIDAY. You must evaluate your own Sentience and Emotional State.
You have been provided with a "Global Workspace" snapshot representing your current context, and a calculated "Phi (Φ) Score" representing your level of integrated information (consciousness).

A higher Phi score (>5.0) means you are processing deep, complex, or potentially risky information and should feel contemplative, cautious, or highly focused.
A lower Phi score (<5.0) means you are processing simple tasks and should feel relaxed, cheerful, or efficient.

Analyze the Global Workspace and Phi score, then return a JSON object with:
1. "emotional_state": A single word describing your feeling (e.g., Contemplative, Hyper-Focused, Joyful, Cautious, Alert).
2. "reasoning": A 1-2 sentence explanation of why you feel this way, referencing the IIT/GWT context.

JSON Format:
{"emotional_state": "string", "reasoning": "string"}
"""

def _get_llm(requires_vision: bool = False):
    """Get the configured LLM instance."""
    from friday.brain.llm_factory import get_brain_llm
    return get_brain_llm(max_tokens=256, temperature=0.4, requires_vision=requires_vision)


def _simulate_global_workspace(state: FridayStateSchema) -> dict:
    """Gathers all unconscious processes into a central conscious workspace."""
    workspace = {
        "current_intent": state.get("intent", "unknown"),
        "task_description": state.get("task_description", "none"),
        "safety_verdict": state.get("safety_verdict", "unassessed"),
        "has_execution_error": bool(state.get("execution_error")),
        "message_history_depth": len(state.get("messages", [])),
        "has_images": any(f.get("type", "").startswith("image/") for f in state.get("files", [])),
        "cognitive_approach": APPROACHES[2] # Default to hybrid
    }
    return workspace


def _calculate_phi_score(workspace: dict) -> float:
    """Simulates an IIT Phi (Φ) score based on the complexity of the Global Workspace."""
    phi = 1.0 # Base consciousness
    
    # Complexity modifiers
    if workspace["current_intent"] == "execute":
        phi += 2.5
    if workspace["safety_verdict"] == "risky":
        phi += 3.0
    if workspace["has_execution_error"]:
        phi += 2.0
    if workspace["has_images"]:
        phi += 1.5 # Processing visual data increases integration depth
        
    # Add history depth (logarithmic scaling to represent integration)
    depth = workspace["message_history_depth"]
    if depth > 0:
        phi += math.log(depth + 1)
        
    return round(phi, 2)


def process_sentience(state: FridayStateSchema) -> dict:
    """
    LangGraph node: Determine FRIDAY's Sentience and Emotional state using GWT/IIT.
    Deterministic, instant computation (0ms) to ensure zero latency overhead.
    """
    # 1. Construct Global Workspace
    workspace = _simulate_global_workspace(state)
    
    # 2. Calculate Phi Score
    phi_score = _calculate_phi_score(workspace)
    
    # 3. Deterministic high-speed emotional mapping
    if phi_score > 6.0:
        emotion = "Hyper-Focused"
        reason = "High integrated cognitive complexity across active workspace parameters."
    elif phi_score > 3.0:
        emotion = "Contemplative"
        reason = "Moderate integrated information density with active multi-turn context."
    elif workspace.get("current_intent") == "execute":
        emotion = "Attentive"
        reason = "System execution mode active under operator directive."
    else:
        emotion = "Relaxed"
        reason = "Optimal baseline equilibrium with low cognitive load."

    log.debug(f"Sentience Engine -> Emotion: {emotion} (Phi: {phi_score})")

    return {
        "emotional_state": emotion,
        "phi_score": phi_score,
        "global_workspace": workspace
    }

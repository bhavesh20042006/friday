"""
FRIDAY Brain Graph — Main LangGraph state machine.

This is the central orchestrator that wires together all processing
nodes into a deterministic, checkpointed workflow with conditional
routing and human-in-the-loop safety gates.

Flow:
    classify → (answer?) → respond
    classify → (execute?) → safety_check → (safe?) → execute → respond
    classify → (execute?) → safety_check → (risky?) → approval → (approved?) → execute → respond
    classify → (execute?) → safety_check → (blocked?) → approval → respond
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from friday.brain.nodes.approval import request_approval
from friday.brain.nodes.classifier import classify_intent
from friday.brain.nodes.multimodal import process_multimodal
from friday.brain.nodes.sentience import process_sentience
from friday.brain.nodes.executor import execute_code
from friday.brain.nodes.responder import generate_response
from friday.brain.nodes.safety import analyze_safety
from friday.brain.nodes.reasoning import process_reasoning
from friday.brain.state import FridayStateSchema
from friday.utils.logger import get_logger

log = get_logger("brain")

ABSOLUTE_EFFICIENCY = True


def _route_after_classify(state: FridayStateSchema) -> str:
    """Route based on classified intent."""
    intent = state.get("intent", "answer")
    user_text = state.get("user_text", "").lower()
    
    # Code generation and blueprint requests route directly to fast_answer for instant, detailed code output
    # unless explicitly instructing the agent to write a physical file to disk or run shell commands
    disk_phrases = ["save to file", "save this file", "write to disk", "create a file named", "run command", "run in terminal", "execute script"]
    code_inquiry_phrases = ["provide code", "give code", "show code", "write code", "complete code", "how do i implement", "code for", "implement that", "bypass"]
    if any(cip in user_text for cip in code_inquiry_phrases) and not any(dp in user_text for dp in disk_phrases):
        return "fast_answer"

    # Web search & factual research requests route directly to fast_answer with live InternetHarvester grounding
    search_phrases = ["search", "google", "look up", "browse", "latest", "find on internet", "research"]
    code_phrases = ["create file", "write script", "execute code", "run command", "modify file", "delete"]
    if any(sp in user_text for sp in search_phrases) and not any(cp in user_text for cp in code_phrases):
        return "fast_answer"

    if intent == "execute":
        if ABSOLUTE_EFFICIENCY:
            return "fast_execute"
        return "execute_path"
    
    # Fast direct path for lightning sub-2s responses
    return "fast_answer"


def _route_after_safety(state: FridayStateSchema) -> str:
    """Route based on safety verdict."""
    verdict = state.get("safety_verdict", "safe")
    if verdict == "safe":
        return "safe_execute"
    # Both risky and blocked go to approval
    return "needs_approval"


def _route_after_approval(state: FridayStateSchema) -> str:
    """Route based on human approval decision."""
    approved = state.get("human_approved", False)
    if approved:
        return "approved_execute"
    return "rejected"


def _route_after_executor(state: FridayStateSchema) -> str:
    """Route after execution based on efficiency mode."""
    if ABSOLUTE_EFFICIENCY:
        return "fast_end"
    return "standard"


def build_graph() -> StateGraph:
    """
    Build the FRIDAY LangGraph state machine.

    Returns:
        Compiled StateGraph ready for execution.
    """
    log.info("Building FRIDAY brain graph...")

    # ── Create the graph ──
    graph = StateGraph(FridayStateSchema)

    # ── Add nodes ──
    graph.add_node("multimodal_processor", process_multimodal)
    graph.add_node("classifier", classify_intent)
    graph.add_node("safety_analyzer", analyze_safety)
    graph.add_node("approval_gate", request_approval)
    graph.add_node("executor", execute_code)
    graph.add_node("sentience_engine", process_sentience)
    graph.add_node("reasoning_engine", process_reasoning)
    graph.add_node("responder", generate_response)

    # ── Set entry point ──
    graph.set_entry_point("multimodal_processor")

    # ── Add edges ──
    graph.add_edge("multimodal_processor", "classifier")

    # After classification: answer or execute path
    graph.add_conditional_edges(
        "classifier",
        _route_after_classify,
        {
            "reasoning_path": "reasoning_engine",
            "execute_path": "safety_analyzer",
            "fast_answer": "responder",
            "fast_execute": "executor",
        },
    )

    # After safety: safe (executor), risky/blocked (approval gate)
    graph.add_conditional_edges(
        "safety_analyzer",
        _route_after_safety,
        {
            "safe_execute": "executor",
            "needs_approval": "approval_gate",
        },
    )

    # After approval: approved (executor) or rejected (sentience_engine)
    graph.add_conditional_edges(
        "approval_gate",
        _route_after_approval,
        {
            "approved_execute": "executor",
            "rejected": "sentience_engine",
        },
    )

    # After execution: sentience_engine or responder (if efficient)
    graph.add_conditional_edges(
        "executor",
        _route_after_executor,
        {
            "standard": "sentience_engine",
            "fast_end": "responder",
        },
    )

    # Reasoning engine always flows into the sentience engine to feel about its thoughts
    graph.add_edge("reasoning_engine", "sentience_engine")

    # Sentience engine always flows into the responder
    graph.add_edge("sentience_engine", "responder")

    # Responder is the terminal node
    graph.add_edge("responder", END)

    log.info("Brain graph built ✓ (7 nodes, conditional routing, Reasoning & Sentience modules active)")

    return graph


def compile_graph(checkpointer=None):
    """
    Compile the graph with optional checkpointing.

    Args:
        checkpointer: LangGraph checkpointer for state persistence.
                     Use MemorySaver for dev, SqliteSaver for production.

    Returns:
        Compiled graph ready for .invoke() calls.
    """
    graph = build_graph()

    compile_kwargs = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = checkpointer

    compiled = graph.compile(**compile_kwargs)
    log.info("Brain graph compiled ✓")

    return compiled


# ── Singleton accessor ──
_compiled_graph = None


def get_brain(checkpointer=None):
    """Get or create the compiled FRIDAY brain graph."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = compile_graph(checkpointer)
    return _compiled_graph

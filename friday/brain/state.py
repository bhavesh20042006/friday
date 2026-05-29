"""
FRIDAY Brain State — TypedDict schema for the LangGraph state machine.

This defines the complete state that flows through every node in the
FRIDAY processing pipeline. LangGraph automatically manages state
persistence and serialization via checkpointing.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from langgraph.graph.message import add_messages


class FridayState(dict):
    """
    Complete state schema for the FRIDAY LangGraph pipeline.

    Every node reads from and writes to this state. LangGraph handles
    merging updates automatically.

    Fields:
        user_text: Transcribed speech from Whisper
        audio_verified: Whether biometric auth passed
        speaker_id: Authenticated speaker identifier

        intent: Classified intent (answer/execute/clarify)
        intent_confidence: How confident the classifier is

        generated_code: Python code from SmolAgents (if executing)
        task_description: Natural language description of what to execute
        safety_verdict: Result of safety analysis
        risk_reasons: Why the code was flagged as risky
        human_approved: Whether the user approved risky execution

        execution_result: Output from SmolAgents code execution
        execution_error: Error message if execution failed

        response_text: Final text response to speak back

        messages: Conversation history (managed by add_messages reducer)
    """
    pass


# Using annotations for the state schema so LangGraph can properly
# handle reducers (especially for messages).
from typing import TypedDict

class FridayStateSchema(TypedDict, total=False):
    # ── Input ──
    user_text: str
    audio_verified: bool
    speaker_id: str
    files: list[dict]
    audio_data: str | None

    # ── Routing ──
    intent: Literal["answer", "execute", "clarify"]
    intent_confidence: float

    # ── Execution ──
    generated_code: str
    task_description: str
    safety_verdict: Literal["safe", "risky", "blocked"]
    risk_reasons: list[str]
    human_approved: bool | None

    # ── Results ──
    execution_result: str
    execution_error: str

    # ── Output & Sentience ──
    response_text: str
    emotional_state: str
    phi_score: float
    global_workspace: dict[str, Any]
    reasoning_chain: dict[str, Any]

    # ── Memory ──
    messages: Annotated[list, add_messages]

"""
FRIDAY Emotion Engine Node -- Analyzes context to determine emotional state.

This module gives FRIDAY simulated sentience by tracking how he "feels"
about the conversation.
"""

from __future__ import annotations

import json
from langchain_core.messages import HumanMessage, SystemMessage

from friday.brain.prompts import EMOTION_PROMPT
from friday.brain.state import FridayStateSchema
from friday.utils.logger import get_logger

log = get_logger("brain")


def _get_llm():
    """Get the configured LLM instance for fast classification."""
    from friday.brain.llm_factory import get_brain_llm
    # Use low temp for consistent JSON parsing, but high enough for emotion nuance
    return get_brain_llm(max_tokens=256, temperature=0.3)


def determine_emotion(state: FridayStateSchema) -> dict:
    """
    LangGraph node: Determine FRIDAY's emotional state.

    Reads: user_text, messages
    Writes: emotional_state
    """
    user_text = state.get("user_text", "")
    history = state.get("messages", [])

    llm = _get_llm()

    # Build message chain
    messages = [
        SystemMessage(content=EMOTION_PROMPT)
    ]

    # Add a bit of recent history for context (last 4 messages)
    if history:
        for msg in history[-4:]:
            messages.append(msg)

    messages.append(HumanMessage(content=user_text))

    try:
        # Request JSON mode if supported by the provider, else rely on prompt
        from friday.config import get_settings
        settings = get_settings()
        
        from friday.brain.llm_factory import extract_text_content

        # Groq and OpenAI support response_format={"type": "json_object"}
        if settings.llm_provider in ["groq", "openai"]:
            response = llm.invoke(messages, response_format={"type": "json_object"})
        else:
            response = llm.invoke(messages)

        content = extract_text_content(response.content)
        
        # Clean up markdown code blocks if the LLM wrapped the JSON
        if content.startswith("```json"):
            content = content[7:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

        data = json.loads(content)
        emotion = data.get("emotional_state", "Focused")
        reasoning = data.get("reasoning", "")
        
        log.info(f"Emotional State: {emotion} ({reasoning})")
        
        return {"emotional_state": emotion}

    except Exception as e:
        log.error(f"Emotion Engine error: {e}")
        # Default to Focused if parsing fails
        return {"emotional_state": "Focused"}

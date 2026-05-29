"""
FRIDAY Classifier Node — Intent classification for routing.

Determines whether the user wants a direct answer, code execution,
or needs clarification. Routes the pipeline accordingly.
"""

from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from friday.brain.prompts import CLASSIFIER_PROMPT, FRIDAY_SYSTEM_PROMPT
from friday.brain.state import FridayStateSchema
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("brain")


def _get_llm(requires_vision: bool = False):
    """Get the configured LLM instance."""
    from friday.brain.llm_factory import get_brain_llm
    return get_brain_llm(max_tokens=256, temperature=0.0, requires_vision=requires_vision)


def classify_intent(state: FridayStateSchema) -> dict:
    """
    LangGraph node: Classify user intent.

    Reads: user_text
    Writes: intent, intent_confidence
    """
    user_text = state.get("user_text", "")

    if not user_text:
        log.warning("Empty user text — defaulting to 'clarify'")
        return {"intent": "clarify", "intent_confidence": 0.0}

    log.info(f"Classifying intent for: \"{user_text[:60]}...\"")

    llm = _get_llm(requires_vision=bool(state.get("files")))
    
    # Build content list for multi-modal support
    content = [{"type": "text", "text": f"User said: \"{user_text}\""}]
    for f in state.get("files", []):
        if f.get("type", "").startswith("image/"):
            content.append({
                "type": "image_url",
                "image_url": {"url": f.get("data", "")}
            })

    messages = [
        SystemMessage(content=CLASSIFIER_PROMPT),
        HumanMessage(content=content),
    ]

    try:
        response = llm.invoke(messages)
        content = response.content.strip()

        # Parse JSON response
        # Handle potential markdown code block wrapping
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        result = json.loads(content)
        intent = result.get("intent", "answer")
        confidence = result.get("confidence", 0.5)
        reasoning = result.get("reasoning", "")

        log.info(
            f"Intent: [bold]{intent}[/] (confidence: {confidence:.2f}) — {reasoning}"
        )

        event_bus.emit("intent_classified", {
            "intent": intent,
            "confidence": confidence,
            "reasoning": reasoning,
        })

        return {
            "intent": intent,
            "intent_confidence": confidence,
        }

    except json.JSONDecodeError as e:
        log.error(f"Failed to parse classifier response: {e}")
        log.debug(f"Raw response: {content}")
        # Default to answer for safety
        return {"intent": "answer", "intent_confidence": 0.3}

    except Exception as e:
        log.error(f"Classifier error: {e}")
        return {"intent": "answer", "intent_confidence": 0.0}

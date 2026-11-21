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

    # Fast Instant Intent Heuristics (0ms latency, zero cloud API wait)
    text_lower = user_text.lower().strip()
    exec_phrases = ["run", "execute", "create file", "write file", "save file", "write script", "run script", "install", "pip install", "delete", "terminal", "powershell", "cmd"]
    if any(ep in text_lower for ep in exec_phrases) and not any(q in text_lower for q in ["how to run", "how to execute", "explain how"]):
        log.info("Fast intent matched: execute (confidence: 0.98)")
        return {"intent": "execute", "intent_confidence": 0.98}

    conversational_phrases = ["hi", "hello", "hey", "status", "who are you", "what can you do", "how are you", "explain", "tell me", "what is", "why", "who is", "help"]
    if any(text_lower.startswith(cp) or text_lower == cp for cp in conversational_phrases):
        log.info("Fast intent matched: answer (confidence: 0.99)")
        return {"intent": "answer", "intent_confidence": 0.99}

    # Fast intent classification: only send first 400 characters to conserve rate limits
    sample_text = user_text[:400]
    
    # Build content list for multi-modal support
    content = [{"type": "text", "text": f"User said: \"{sample_text}\""}]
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
        llm = _get_llm(requires_vision=bool(state.get("files")))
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

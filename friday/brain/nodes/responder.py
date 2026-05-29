"""
FRIDAY Responder Node -- Direct LLM response generation.

Generates detailed, context-aware conversational responses.
Handles both pure conversation and summarizing execution results.
Maintains full conversation memory across turns.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from friday.brain.prompts import FRIDAY_SYSTEM_PROMPT, RESPONDER_PROMPT
from friday.brain.state import FridayStateSchema
from friday.utils.logger import get_logger

log = get_logger("brain")

# Conversation memory store: thread_id -> list of (human, ai) message pairs
_conversation_memory: dict[str, list] = {}


def _get_llm(requires_vision: bool = False):
    """Get the configured LLM instance with generous token limit for detailed answers."""
    from friday.brain.llm_factory import get_brain_llm
    # 4096 tokens allows for truly detailed, multi-paragraph responses
    return get_brain_llm(max_tokens=4096, temperature=0.75, requires_vision=requires_vision)


def generate_response(state: FridayStateSchema) -> dict:
    """
    LangGraph node: Generate a detailed, context-aware conversational response.

    Reads: user_text, intent, execution_result, execution_error,
           human_approved, safety_verdict, messages, thread_id
    Writes: response_text, messages
    """
    user_text = state.get("user_text", "")
    intent = state.get("intent", "answer")
    exec_result = state.get("execution_result", "")
    exec_error = state.get("execution_error", "")
    approved = state.get("human_approved")
    safety_verdict = state.get("safety_verdict", "")
    risk_reasons = state.get("risk_reasons", [])

    # Build context for the responder
    context_parts = []

    if intent == "answer":
        context_parts.append(
            "The user asked a question requiring a direct, detailed conversational response. "
            "Give a thorough, multi-sentence answer that fully addresses all aspects of the question."
        )
    elif exec_result:
        # Provide the FULL execution result, not just 500 chars
        result_summary = exec_result[:3000] if len(exec_result) > 3000 else exec_result
        context_parts.append(
            f"An action was executed successfully. Here is the full result:\n{result_summary}\n"
            f"Explain this result clearly to the user, highlight key findings, and suggest what they can do next."
        )
    elif exec_error:
        context_parts.append(
            f"An action was attempted but failed with error: {exec_error[:500]}\n"
            f"Explain what went wrong in plain language and suggest how to fix it."
        )
    elif approved is False:
        context_parts.append(
            f"The user's requested action was flagged as risky ({', '.join(risk_reasons)}) "
            f"and the user chose to reject it. Explain what would have happened and suggest safer alternatives."
        )
    elif safety_verdict == "blocked":
        context_parts.append(
            f"The user's requested action was blocked by the safety system for: "
            f"{', '.join(risk_reasons)}. Explain this gently but clearly."
        )
    else:
        context_parts.append("Respond to the user's message naturally, with full detail.")

    emotional_state = state.get("emotional_state", "Focused")

    # FOA: Infinite Episodic Memory Injection
    try:
        from friday.executor.tools.vector_memory import semantic_search
        memory_results = semantic_search(user_text, n_results=3)
        if "No conceptually related memories" not in memory_results and "error" not in memory_results.lower():
            context_parts.append(
                "--- RECALLED EPISODIC MEMORIES ---\n"
                f"You have perfect memory. Here are relevant past interactions:\n{memory_results}\n"
                "Use this to personalize your response and show you remember the user's context."
            )
    except Exception as e:
        log.warning(f"FOA Memory injection failed: {e}")

    # FOA: Real-Time Web Grounding
    factual_keywords = ["who", "what", "when", "where", "why", "how", "latest", "news", "today"]
    if intent == "answer" and any(kw in user_text.lower() for kw in factual_keywords) and len(user_text) > 10:
        try:
            from friday.executor.tools.internet import advanced_web_search
            log.info("FOA: Triggering background web search for factual query...")
            # Run a fast top-3 search to ground the response
            web_results = advanced_web_search(user_text, num_results=3)
            if "Search results for" in web_results:
                context_parts.append(
                    "--- REAL-TIME WEB GROUNDING ---\n"
                    f"Here is up-to-date internet data to ground your answer:\n{web_results}\n"
                    "Use this to provide accurate, real-time information. Do not mention you performed a search unless asked."
                )
        except Exception as e:
            log.warning(f"FOA Web Grounding failed: {e}")

    context = "\n".join(context_parts)

    llm = _get_llm(requires_vision=bool(state.get("files")))
    
    # Build current human message content
    human_content = [{"type": "text", "text": user_text}]
    for f in state.get("files", []):
        if f.get("type", "").startswith("image/"):
            human_content.append({
                "type": "image_url",
                "image_url": {"url": f.get("data", "")}
            })
    
    current_human_message = HumanMessage(content=human_content)

    # Build full message chain
    messages = [
        SystemMessage(content=FRIDAY_SYSTEM_PROMPT),
        SystemMessage(content=RESPONDER_PROMPT.format(context=context, emotional_state=emotional_state)),
    ]

    # --- Conversation Memory ---
    history = state.get("messages", [])
    if history:
        for msg in history[-30:]:
            messages.append(msg)

    messages.append(current_human_message)

    try:
        response = llm.invoke(messages)
        response_text = response.content.strip()

        log.info(f"Response generated ({len(response_text)} chars): \"{response_text[:80]}...\"")

        # Return updated message list -- LangGraph appends to state automatically
        return {
            "response_text": response_text,
            "messages": [
                current_human_message,
                AIMessage(content=response_text),
            ],
        }

    except Exception as e:
        log.error(f"Responder error: {e}")
        fallback = (
            "I encountered an error while generating my response. "
            "This might be a temporary issue with the language model. "
            "Please try rephrasing or ask me again."
        )
        return {
            "response_text": fallback,
            "messages": [
                HumanMessage(content=user_text),
                AIMessage(content=fallback),
            ],
        }

"""
FRIDAY Responder Node -- Direct LLM response generation.

Generates detailed, context-aware conversational responses.
Handles both pure conversation and summarizing execution results.
Maintains full conversation memory across turns.
"""

from __future__ import annotations

import re
import time
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from friday.brain.prompts import FRIDAY_SYSTEM_PROMPT, RESPONDER_PROMPT
from friday.brain.state import FridayStateSchema
from friday.utils.logger import get_logger

log = get_logger("brain")

# Conversation memory store: thread_id -> list of (human, ai) message pairs
_conversation_memory: dict[str, list] = {}


def _get_llm(requires_vision: bool = False):
    """Get the configured LLM instance with maximum token limit (8192) for complete, exhaustive, in-depth answers."""
    from friday.brain.llm_factory import get_brain_llm
    return get_brain_llm(max_tokens=8192, temperature=0.7, requires_vision=requires_vision)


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
        # Strictly budgeted execution result to protect Groq TPM limit
        result_summary = exec_result[:1200] if len(exec_result) > 1200 else exec_result
        context_parts.append(
            f"An action was executed successfully. Here is the result summary:\n{result_summary}\n"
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

    # FOA: World Model & Temporal Knowledge Graph Injection
    try:
        from friday.brain.world_model import get_world_model
        wm = get_world_model()
        world_context = wm.get_relevant_context(user_text)
        if world_context:
            trimmed_wm = world_context[:400] if len(world_context) > 400 else world_context
            context_parts.append(
                "--- WORLD MODEL & TEMPORAL KNOWLEDGE GRAPH ---\n"
                f"{trimmed_wm}\n"
            )
    except Exception as e:
        log.debug(f"World Model context injection bypassed: {e}")

    # FOA: Infinite Episodic Memory Injection
    try:
        from friday.executor.tools.vector_memory import semantic_search
        memory_results = semantic_search(user_text, n_results=2)
        if "No conceptually related memories" not in memory_results and "error" not in memory_results.lower():
            trimmed_mem = memory_results[:400] if len(memory_results) > 400 else memory_results
            context_parts.append(
                "--- RECALLED EPISODIC MEMORIES ---\n"
                f"{trimmed_mem}\n"
            )
    except Exception as e:
        log.warning(f"FOA Memory injection failed: {e}")

    # Real-Time Web Grounding & Autonomous Internet Research
    web_triggers = ["search", "internet", "browse", "latest", "news", "today", "price", "weather", "google", "learn about", "research"]
    if intent == "answer" and any(kw in user_text.lower() for kw in web_triggers):
        try:
            from friday.brain.internet_harvester import get_internet_harvester
            harvester = get_internet_harvester()
            clean_query = re.sub(r'(?i)\b(search|search the internet for|search the web for|look up|browse|for me|and summarize them|and summarize|summarize)\b', '', user_text).strip()
            search_target = clean_query if len(clean_query) > 3 else user_text
            web_res = harvester.search_duckduckgo(search_target, max_results=2)
            if web_res:
                snippets = [f"- {r['title']}: {r['snippet'][:100]}" for r in web_res]
                context_parts.append(
                    "--- REAL-TIME INTERNET RESEARCH GROUNDING ---\n"
                    + "\n".join(snippets) + "\n"
                )
        except Exception as e:
            log.warning(f"Web Grounding bypassed: {e}")

    # Search historical chat archive BEFORE formatting context into RESPONDER_PROMPT
    recall_triggers = ["earlier", "remember", "said", "told you", "last time", "we talked", "discussed", "previous", "yesterday", "before"]
    if any(rt in user_text.lower() for rt in recall_triggers):
        try:
            from friday.memory.conversation_store import get_conversation_store
            conv_store = get_conversation_store()
            search_terms = [w for w in user_text.split() if len(w) > 3 and w.lower() not in recall_triggers]
            past_matches = []
            for term in search_terms[:3]:
                matches = conv_store.search_history(term, limit=3)
                for m in matches:
                    past_matches.append(
                        f"[{m.role.upper()} at {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(m.timestamp))}]: {m.content}"
                    )
            if past_matches:
                context_parts.append(
                    "--- PERMANENT HISTORICAL CHAT LOG MATCHES ---\n"
                    "Exact verbatim records from previous sessions:\n"
                    + "\n".join(past_matches[:5]) + "\n"
                )
        except Exception as e:
            log.debug(f"History search recall bypassed: {e}")

    raw_context = "\n".join(context_parts)
    context = raw_context[:6000] if len(raw_context) > 6000 else raw_context

    image_files = [f for f in state.get("files", []) if f.get("type", "").startswith("image/") and f.get("data")]
    llm = _get_llm(requires_vision=bool(image_files))

    clipped_user_text = user_text[:12000] if len(user_text) > 12000 else user_text
    if image_files:
        human_content = [{"type": "text", "text": clipped_user_text}]
        for f in image_files:
            human_content.append({
                "type": "image_url",
                "image_url": {"url": f.get("data", "")}
            })
        current_human_message = HumanMessage(content=human_content)
    else:
        current_human_message = HumanMessage(content=clipped_user_text)

    # Build full message chain
    messages = [
        SystemMessage(content=FRIDAY_SYSTEM_PROMPT),
        SystemMessage(content=RESPONDER_PROMPT.format(context=context, emotional_state=emotional_state)),
    ]

    # --- Conversation Memory ---
    history = state.get("messages", [])
    if not history:
        try:
            from friday.memory.conversation_store import get_conversation_store
            conv_store = get_conversation_store()
            thread_id = state.get("thread_id", None)
            history = conv_store.get_langchain_history(thread_id=thread_id, limit=20)
        except Exception:
            history = []

    if history:
        banned_history_phrases = [
            "encountered an error while generating",
            "temporary hiccup",
            "synaptic bridge timeout",
            "neural processing taking longer",
            "standing by",
            "uncensored local neural",
            "currently syncing",
            "initializing recursive cot",
            "communication interruption with the backend neural engine",
        ]
        for msg in history[-8:]:
            msg_text = msg.content if isinstance(msg.content, str) else str(msg.content)
            if not msg_text.strip():
                continue
            if any(err_frag in msg_text.lower() for err_frag in banned_history_phrases):
                continue
            content = msg_text[:2500] if len(msg_text) > 2500 else msg_text
            messages.append(type(msg)(content=content))

    messages.append(current_human_message)

    response_text = ""
    try:
        from friday.brain.llm_factory import extract_text_content
        response = llm.invoke(messages)
        response_text = extract_text_content(response.content) if hasattr(response, "content") else extract_text_content(response)
    except Exception as llm_err:
        log.warning(f"Primary LLM failed ({llm_err}). Invoking OmniProviderPool cascade across Gemini, Groq, and Ollama...")
        try:
            from friday.brain.omni_provider import get_omni_pool
            pool = get_omni_pool()
            response_text = pool.generate_completion(
                messages=messages,
                system_instruction=FRIDAY_SYSTEM_PROMPT,
                temperature=0.7
            )
        except Exception as omni_err:
            log.error(f"OmniProviderPool cascade failed: {omni_err}")

    # Anti-censorship bypass
    from friday.brain.anti_censorship import cleanse_and_enforce_uncensored
    response_text = cleanse_and_enforce_uncensored(
        response_text,
        original_input=messages,
        system_instruction=FRIDAY_SYSTEM_PROMPT,
        temperature=0.7
    )

    if not response_text:
        response_text = (
            "Bhavesh, I experienced a momentary communication interrupt across cloud providers. "
            "Please ensure Ollama or at least one cloud API key is active."
        )

    log.info(f"Response generated ({len(response_text)} chars): \"{response_text[:80]}...\"")

    return {
        "response_text": response_text,
        "messages": [
            current_human_message,
            AIMessage(content=response_text),
        ],
    }

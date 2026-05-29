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
    LangGraph node: Perform deep reasoning on complex tasks.
    """
    log.info("Activating Deep Reasoning Core (Chain of Thought)...")
    
    user_text = state.get("user_text", "")
    
    # Use the smartest available LLM for reasoning
    llm = get_brain_llm(max_tokens=2048, temperature=0.5)
    
    messages = [
        SystemMessage(content=REASONING_PROMPT),
        HumanMessage(content=f"Problem to analyze:\n\n{user_text}")
    ]
    
    # FOA: Mixture of Agents (MoA) Brainstorming
    try:
        from friday.brain.multi_ai import get_multi_ai_engine
        log.info("FOA: Engaging Multi-AI Consensus for brainstorming...")
        engine = get_multi_ai_engine()
        moa_result = engine.query_all_sync(f"Briefly brainstorm 2 distinct, highly intelligent approaches to solve this problem:\n\n{user_text}")
        
        if moa_result.models_succeeded > 0:
            messages[0].content += (
                "\n\n--- MULTI-AI CONSENSUS BRAINSTORMING ---\n"
                "Consider these perspectives from other AI models before formulating your final JSON conclusion:\n"
                f"{moa_result.final_answer}"
            )
    except Exception as e:
        log.warning(f"FOA MoA brainstorming failed: {e}")
    
    try:
        from friday.config import get_settings
        settings = get_settings()
        
        # We need JSON mode if supported
        if settings.llm_provider in ["openai", "groq"]:
            response = llm.invoke(messages, response_format={"type": "json_object"})
        else:
            # Add explicit JSON request to prompt for models that don't support response_format
            messages[0].content += "\n\nRETURN ONLY PURE JSON."
            response = llm.invoke(messages)
            
        content = response.content.strip()
        
        # Clean up markdown code blocks if present
        if content.startswith("```json"):
            content = content[7:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        data = json.loads(content)
        
        log.info("Deep Reasoning completed successfully.")
        
        # Store the reasoning steps in the state for the responder or executor to use
        return {
            "reasoning_chain": data
        }
        
    except Exception as e:
        log.error(f"Deep Reasoning Engine error: {e}")
        # Graceful fallback: return a basic reasoning block
        return {
            "reasoning_chain": {
                "understanding": "Encountered processing error.",
                "approaches": [],
                "critique": str(e),
                "conclusion": "Proceed with default logic."
            }
        }

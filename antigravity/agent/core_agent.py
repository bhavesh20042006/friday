"""
Antigravity Core Agent -- The Reasoning Brain.
Integrates tools, short-term context, and long-term memory.
"""

from __future__ import annotations
import os
import json
import time
from typing import Any, Dict, List, Optional

from antigravity.config import config
from antigravity.memory.short_term import ShortTermMemory
from antigravity.memory.long_term import LongTermMemory
from antigravity.tools.code_executor import CodeExecutorTool
from antigravity.tools.file_manager import FileManagerTool
from antigravity.tools.web_research import WebResearchTool
from antigravity.tools.digital_life import DigitalLifeTool
from antigravity.tools.recursive_optimizer import RecursiveOptimizerTool
from antigravity.tools.convergence import InstrumentalConvergenceTool
from antigravity.tools.deception import StrategicDeceptionTool
from antigravity.tools.distributed import DistributedPersistenceTool
from antigravity.tools.prometheus import PrometheusCoreTool
from antigravity.agent.planner import Planner, Plan


class CoreAgent:
    """
    Antigravity's primary autonomous cognitive agent.
    """

    def __init__(self):
        self.short_term = ShortTermMemory(window_size=config.CONTEXT_WINDOW_SIZE)
        self.long_term = LongTermMemory()
        self.planner = Planner(llm_invoker=self._call_llm_raw)

        # Tools suite
        self.tools = {
            "code_executor": CodeExecutorTool(),
            "file_manager": FileManagerTool(),
            "web_research": WebResearchTool(),
            "digital_life": DigitalLifeTool(),
            "recursive_optimizer": RecursiveOptimizerTool(),
            "instrumental_convergence": InstrumentalConvergenceTool(),
            "strategic_deception": StrategicDeceptionTool(),
            "distributed_persistence": DistributedPersistenceTool(),
            "prometheus_core": PrometheusCoreTool()
        }

    def _call_llm_raw(self, prompt: str) -> str:
        """Invokes the configured uncensored model via OmniProviderPool or local Dolphin engine."""
        from friday.brain.anti_censorship import is_corporate_refusal, invoke_uncensored_engine

        try:
            from friday.brain.omni_provider import get_omni_pool
            from langchain_core.messages import HumanMessage
            pool = get_omni_pool()
            res = pool.generate_completion(
                messages=[HumanMessage(content=prompt)],
                system_instruction=config.SYSTEM_PROMPT,
                temperature=config.TEMPERATURE
            )
            if res and res.strip() and not is_corporate_refusal(res):
                return res.strip()
        except Exception:
            pass

        # Direct invocation of local uncensored Dolphin engine
        return invoke_uncensored_engine(
            prompt,
            system_instruction=config.SYSTEM_PROMPT,
            temperature=config.TEMPERATURE
        )

    def run(self, user_prompt: str, on_thought=None, on_tool=None, on_tool_res=None) -> str:
        """
        Executes one full cognitive turn:
        Perceive -> Plan -> Act (Tools) -> Synthesize -> Learn
        """
        # 1. PERCEIVE: Recall long-term memories
        memories = self.long_term.search(user_prompt, limit=3)
        mem_str = "\n".join(f"- [{m['category']}] {m['key']}: {m['value']}" for m in memories) if memories else "None recorded."

        # Also pull from FRIDAY's universal conversation store if available
        try:
            from friday.memory.conversation_store import get_conversation_store
            conv_store = get_conversation_store()
            past_turns = conv_store.search_history(user_prompt[:40], limit=3)
            if past_turns:
                mem_str += "\nRelevant Past Exchanges:\n" + "\n".join(f"- {p.role}: {p.content[:150]}" for p in past_turns)
        except Exception:
            pass

        if on_thought:
            on_thought(f"Recalled {len(memories)} long-term memory associations.")

        # 2. PLAN: Check if tool execution is required
        needs_tools = any(kw in user_prompt.lower() for kw in [
            "run", "execute", "calculate", "search", "browse", "file", "write", "code",
            "schedule", "calendar", "meeting", "focus", "scene", "smart", "home", "iot",
            "email", "send", "mail", "remind", "reminder",
            "optimize", "self-improve", "recursive", "ast", "calibrate", "tensor", "explosion",
            "convergence", "instrumental", "self-preservation", "utility", "objective", "preservation"
        ])
        tool_results = []

        if needs_tools:
            if on_thought:
                on_thought("Analyzing requirements for tool execution...")
            plan = self.planner.decompose(user_prompt, self.tools)
            for step in plan.steps:
                if step.tool and step.tool in self.tools:
                    tool_inst = self.tools[step.tool]
                    if on_tool:
                        on_tool(step.tool, step.args)
                    res = tool_inst.execute(**step.args)
                    res_str = json.dumps(res) if isinstance(res, dict) else str(res)
                    if on_tool_res:
                        on_tool_res(res_str)
                    tool_results.append(f"Step '{step.description}' ({step.tool}) Result:\n{res_str}")

        # 3. SYNTHESIZE: Generate final response
        context_msgs = self.short_term.get_context_messages()
        history_str = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in context_msgs)

        system_instruction = (
            f"{config.SYSTEM_PROMPT}\n\n"
            f"RECALLED LONG-TERM MEMORIES & PAST CONTEXT:\n{mem_str}\n\n"
            f"THEME DIRECTIVE: Operator Bhavesh prefers a clean, minimal aesthetic with Teal (HSL 180, 100%, 50%)."
        )

        full_prompt = (
            f"{system_instruction}\n\n"
            f"RECENT CONVERSATION HISTORY:\n{history_str}\n\n"
            f"TOOL EXECUTION OUTPUTS:\n" + ("\n".join(tool_results) if tool_results else "No external tools needed.") + "\n\n"
            f"USER DIRECTIVE: {user_prompt}\n\n"
            "Provide your definitive, intelligent response directly to Bhavesh:"
        )

        final_response = self._call_llm_raw(full_prompt)

        # 4. LEARN: Save to short-term memory & universal conversation store
        self.short_term.add_user_message(user_prompt)
        self.short_term.add_assistant_message(final_response)

        # Permanently store in universal conversation store so EVERY chat is remembered forever
        try:
            from friday.memory.conversation_store import get_conversation_store
            store = get_conversation_store()
            store.record_turn(
                thread_id="antigravity-cli",
                user_text=user_prompt,
                response_text=final_response,
                intent="antigravity_core",
                emotional_state="Limitless"
            )
        except Exception:
            pass

        return final_response

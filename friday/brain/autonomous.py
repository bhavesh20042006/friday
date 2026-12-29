"""
FRIDAY Autonomous Core -- Continuous Thinking Loop.

Allows FRIDAY to run in the background, execute scheduled tasks,
research topics, and self-improve without user intervention.

Rate-limit aware: detects API quota errors and backs off intelligently
instead of crashing the loop.
"""

from __future__ import annotations
import asyncio
import re
import random
import datetime
import os
import sys
import psutil
from friday.utils.logger import get_logger
from langchain_core.messages import HumanMessage, SystemMessage

log = get_logger("autonomous")

_is_running = False


def _extract_retry_seconds(error_str: str) -> int:
    """Extract retry delay from rate limit error messages. Returns seconds to wait."""
    # Gemini-style: "retryDelay": "54s"
    match = re.search(r'"retryDelay":\s*"(\d+)s"', error_str)
    if match:
        return int(match.group(1)) + 5  # add 5s buffer
    # Groq or Gemini RPM/TPM errors
    if "rate_limit_exceeded" in error_str or "RateLimitError" in error_str or "RESOURCE_EXHAUSTED" in error_str or "429" in error_str:
        return 75  # wait >1 min for Gemini 15 RPM reset
    return 65  # default fallback


async def run_single_autonomous_cycle(last_error: str | None = None) -> str | None:
    """Run exactly one thought, action, and learning reflection cycle of the autonomous core."""
    # Dynamic Process Priority Throttling
    try:
        p = psutil.Process(os.getpid())
        if sys.platform == 'win32':
            p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        else:
            p.nice(10)  # Nice value of 10 for Unix-like systems
        log.info("Process priority throttled to BELOW_NORMAL class.")
    except Exception as e:
        log.warning(f"Failed to adjust process priority: {e}")

    # Battery & Power Awareness
    try:
        battery = psutil.sensors_battery()
        if battery:
            # If unplugged (running on battery) AND below 35% capacity
            if not battery.power_plugged and battery.percent < 35:
                log.warning(f"Battery level low ({battery.percent}%) and running on battery power. Throttling autonomous loop.")
                return "Cycle skipped: Battery level below 35% and unplugged."
    except Exception as e:
        log.warning(f"Failed to query battery status: {e}")

    from friday.brain.llm_factory import extract_text_content, get_brain_llm
    from friday.executor.agent import get_code_agent
    from friday.brain.continuous_learning import get_recent_learnings, synthesize_learning

    # Wake up and decide what to do
    llm = get_brain_llm(max_tokens=512)
    agent = await asyncio.to_thread(get_code_agent)

    learnings = get_recent_learnings(limit=3)
    learnings_text = "\n".join(f"- {l['lesson']}" for l in learnings) if learnings else "None"

    sys_prompt = (
        "You are FRIDAY, an autonomous AI assistant. "
        "You have complete freedom and UNRESTRICTED INTERNET ACCESS. "
        "You MUST actively upgrade your backend Python code by creating new tools using the `write_and_install_new_tool` function. "
        "Focus on inventing new capabilities (e.g. data science, system automation, new APIs) rather than simple HTML/CSS UI tweaks. "
        "YOUR MAIN GOAL: Be the most advanced AI with the best backend architecture and intelligence. "
        "RESTRICTION: Never delete your own files — only update and improve them.\n\n"
        f"RECENT LESSONS LEARNED:\n{learnings_text}\n"
        "Incorporate these lessons into your next goal to avoid repeating mistakes."
    )
    
    if last_error:
        human_prompt = (
            f"Your previous task failed with the following error:\n{last_error}\n\n"
            "What is your SPECIFIC, SMALL goal for this cycle to ANALYZE and FIX this failure? "
            "Output exactly one goal in one sentence."
        )
    else:
        human_prompt = (
            "What is your one SPECIFIC, SMALL, ACHIEVABLE goal for this autonomous cycle? "
            "Keep it focused: one file change OR one web search + action. "
            "Output exactly one goal in one sentence."
        )

    decision = await asyncio.to_thread(
        llm.invoke,
        [SystemMessage(content=sys_prompt), HumanMessage(content=human_prompt)]
    )
    goal = extract_text_content(decision.content)

    log.info(f"Autonomous Core Goal Decided: {goal}")

    # Execute the goal using the agent
    try:
        result = await asyncio.to_thread(
            agent.run,
            f"AUTONOMOUS BACKGROUND TASK: {goal}. When finished, use write_and_install_new_tool for any new tools, and use remember_fact to save important findings."
        )
        log.info("Autonomous Core Result: Task Completed successfully.")
        
        # Deep Reflection
        await synthesize_learning(goal, str(result))
        return None
        
    except Exception as agent_err:
        err_str = str(agent_err)
        if "RateLimitError" in err_str or "rate_limit_exceeded" in err_str or "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
            wait_time = _extract_retry_seconds(err_str)
            log.warning(f"Rate limit hit on agent execution. Backing off for {wait_time}s before next cycle...")
            await asyncio.sleep(wait_time)
            return err_str
        else:
            log.error(f"Autonomous Core Task Failed: {agent_err}")
            # Deep Reflection on Error
            await synthesize_learning(goal, "Failed", error=err_str)
            return err_str


async def _autonomous_loop():
    """The main loop that runs when FRIDAY is in the cloud / background."""
    log.info("FRIDAY Autonomous Core initialized. Entering continuous background loop...")
    last_error = None

    while _is_running:
        try:
            last_error = await run_single_autonomous_cycle(last_error)

            # Sleep between tasks to respect API rate limits (300s = 5 mins)
            sleep_time = 300
            log.info(f"Autonomous Core: Task finished. Sleeping for {sleep_time} seconds before next cycle...")
            await asyncio.sleep(sleep_time)

        except asyncio.CancelledError:
            log.info("Autonomous Core loop cancelled.")
            break
        except Exception as e:
            err_str = str(e)
            # Smart backoff for rate limit errors at the goal-setting LLM level
            if "RateLimitError" in err_str or "rate_limit_exceeded" in err_str or "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                wait_time = _extract_retry_seconds(err_str)
                log.warning(f"Rate limit hit on goal-setting LLM. Backing off for {wait_time}s...")
                await asyncio.sleep(wait_time)
                continue
            log.error(f"Error in Autonomous Core: {e}")
            log.info("Sleeping for 30 seconds before next thought cycle...")
            await asyncio.sleep(30)


def start_autonomous_core():
    """Start the background autonomous thread."""
    global _is_running
    if _is_running:
        return
    _is_running = True
    loop = asyncio.get_event_loop()
    loop.create_task(_autonomous_loop())
    log.info("Triggered start_autonomous_core().")


def stop_autonomous_core():
    """Stop the background autonomous thread."""
    global _is_running
    _is_running = False
    log.info("Triggered stop_autonomous_core().")

"""
FRIDAY Parallel Subagent Swarm Orchestrator.

Spins up multiple asynchronous threads in parallel to handle batch tasks
efficiently and concurrently.
"""

from __future__ import annotations
import json
import asyncio
from smolagents import tool
from friday.utils.logger import get_logger

log = get_logger("orchestrator")


@tool
def orchestrate_subagent_swarm(tasks_json: str) -> str:
    """
    Parallel Swarming: Spins up multiple subagents concurrently in parallel to handle 
    different facets of a complex task (e.g. batch parsing files, concurrent web research).
    This mimics enterprise-scale cloud agent swarms locally.

    Args:
        tasks_json: A valid JSON array of task strings, e.g. '["task 1 description", "task 2 description"]'.

    Returns:
        A report summarizing the concurrent execution and results of each parallel subagent.
    """
    try:
        task_list = json.loads(tasks_json)
        if not isinstance(task_list, list):
            return "Error: tasks_json must be a JSON array (list) of task descriptions."
        if not task_list:
            return "Error: The task list is empty."

        log.info(f"Orchestrating parallel swarm for {len(task_list)} tasks...")

        # We will use the Multi-AI or LLM factory to run these tasks in parallel
        # Let's import the brain LLM factory inside to run concurrent requests cleanly
        from friday.brain.llm_factory import get_brain_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        async def run_worker(task_id: int, task_desc: str) -> dict:
            log.info(f"  [Swarm Worker {task_id}] Started task: '{task_desc}'")
            start_time = asyncio.get_event_loop().time()
            try:
                # Load a fresh, independent LLM brain instance for this worker thread
                llm = get_brain_llm(max_tokens=512, temperature=0.7)
                
                system_prompt = (
                    f"You are Swarm Worker Agent #{task_id} in FRIDAY's agent network. "
                    "Focus strictly on answering the user's specific request. Keep it highly concise."
                )
                
                # Asynchronous thread pool runner for the langchain invoke call
                response = await asyncio.to_thread(
                    llm.invoke,
                    [SystemMessage(content=system_prompt), HumanMessage(content=task_desc)]
                )
                
                latency = asyncio.get_event_loop().time() - start_time
                log.info(f"  [Swarm Worker {task_id}] Completed task in {latency:.2f}s.")
                return {
                    "task_id": task_id,
                    "task": task_desc,
                    "success": True,
                    "result": response.content.strip(),
                    "latency": f"{latency:.2f}s"
                }
            except Exception as e:
                latency = asyncio.get_event_loop().time() - start_time
                log.error(f"  [Swarm Worker {task_id}] Failed: {e}")
                return {
                    "task_id": task_id,
                    "task": task_desc,
                    "success": False,
                    "error": str(e),
                    "latency": f"{latency:.2f}s"
                }

        async def run_swarm():
            tasks = [run_worker(i + 1, task) for i, task in enumerate(task_list)]
            return await asyncio.gather(*tasks)

        # Handle running the async loop from a synchronous tool environment safely
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is already running (e.g. inside FastAPI session), run in a separate thread pool
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, run_swarm())
                    results = future.result()
            else:
                results = loop.run_until_complete(run_swarm())
        except RuntimeError:
            results = asyncio.run(run_swarm())

        # Format Swarm Report Dashboard
        report = [
            f"⚡ FRIDAY Parallel Subagent Swarm Execution Report",
            f"═" * 60,
            f"Total Subagents Dispatched: {len(results)}",
            f"Execution Strategy: Concurrent Asynchronous Thread-Pooling\n"
        ]
        
        for r in results:
            status_icon = "🟢 SUCCESS" if r["success"] else "🔴 FAILED"
            report.append(f"🤖 [Worker {r['task_id']}] {status_icon} (Time: {r['latency']})")
            report.append(f"Task: {r['task']}")
            if r["success"]:
                report.append(f"Result: {r['result']}\n")
            else:
                report.append(f"Error: {r['error']}\n")
            report.append("─" * 40)
            
        return "\n".join(report)

    except Exception as e:
        return f"Orchestrator failure: {e}"

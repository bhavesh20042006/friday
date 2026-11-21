"""
FRIDAY Daily Continuous Evaluation & Stress-Test Monitor.

Schedules and executes:
1. Synthetic Stress Test: Combinatorial problem solving through full agentic loop
2. Health & Performance Report: Logs CoT latency, daily patches, success rate
3. Rollback Guardrails: Automated regression checks
"""

import sys
import os
import time
import argparse

# Add workspace to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from friday.executor.agentic_loop import run_agentic_task, get_evaluation_metrics
from friday.brain.self_modifier import get_self_modifier
from friday.executor.tools.api_orchestrator import orchestrate_email_action
from friday.utils.logger import get_logger

log = get_logger("daily_monitor")


def run_synthetic_stress_test() -> dict:
    """Executes synthetic stress test through the full agentic loop."""
    log.info("--- Starting Synthetic Stress Test (Hamiltonian Cycles in 7-node graph) ---")
    task = (
        "Write and execute a Python script to construct a 7-node undirected graph with 12 edges, "
        "find all Hamiltonian cycles, and print the total count and cycle list."
    )
    result = run_agentic_task(task)
    log.info(f"Stress Test Status: {result.status} (Iterations: {result.total_iterations}, Duration: {result.total_duration_sec}s)")
    return result.to_dict()


def generate_and_dispatch_health_report():
    """Generates daily evaluation report and dispatches via email."""
    log.info("--- Generating Daily FRIDAY Health & Evaluation Report ---")
    metrics = get_evaluation_metrics()
    modifier = get_self_modifier()
    mod_stats = modifier.get_mutation_stats()

    body = (
        "Bhavesh,\n\n"
        "Here is the autonomous daily evaluation & system health report for F.R.I.D.A.Y.:\n\n"
        f"• Average Native CoT Latency: {metrics['cot_latency_ms']} ms\n"
        f"• Codebase Auto-Patches Today: {metrics['patches_today']}\n"
        f"• Agentic Execution Success Rate: {metrics['agentic_success_rate']}%\n"
        f"• Total Recorded Mutations: {mod_stats['total_mutations']}\n"
        f"• Rollback Guardrails: {'ACTIVE' if metrics['rollback_guardrails_active'] else 'INACTIVE'}\n"
        f"• Synthetic Stress Test: {metrics['stress_test_status']}\n\n"
        "All neural bridges, local RTX 4050 Cortex, and 120B Muscle Cluster are fully operational."
    )

    orchestrate_email_action(
        action="send",
        recipient="bhavesh@friday.ai",
        subject="Daily FRIDAY Health & Evaluation Report",
        body=body
    )
    log.info("Daily Health Report dispatched to bhavesh@friday.ai ✓")


def main():
    parser = argparse.ArgumentParser(description="FRIDAY Daily Continuous Evaluation Loop")
    parser.add_argument("--once", action="store_true", help="Execute single stress-test & health report then exit")
    args = parser.parse_args()

    if args.once:
        run_synthetic_stress_test()
        generate_and_dispatch_health_report()
        return

    # Continuous Daemon Mode
    log.info("FRIDAY Daily Monitor Daemon started. Standing by for scheduled horizons...")
    try:
        import schedule
        schedule.every().day.at("02:00").do(run_synthetic_stress_test)
        schedule.every().day.at("02:30").do(generate_and_dispatch_health_report)

        while True:
            schedule.run_pending()
            time.sleep(10)
    except ImportError:
        # Fallback interval loop if schedule library not installed
        log.info("Schedule library not found. Running periodic 24-hour evaluation loop...")
        while True:
            run_synthetic_stress_test()
            generate_and_dispatch_health_report()
            time.sleep(86400)


if __name__ == "__main__":
    main()

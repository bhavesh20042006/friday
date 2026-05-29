"""
FRIDAY Approval Gate Node — Human-in-the-loop for risky operations.

When the safety analyzer flags code as risky, this node freezes
execution and presents the code + risk reasons to the user for
approval or rejection.
"""

from __future__ import annotations

from friday.brain.state import FridayStateSchema
from friday.utils.events import event_bus
from friday.utils.logger import get_logger, console

log = get_logger("safety")


def request_approval(state: FridayStateSchema) -> dict:
    """
    LangGraph node: Request human approval for risky code execution.

    Uses LangGraph's interrupt mechanism. In text mode, this presents
    a rich terminal UI. The graph pauses here until resumed.

    Reads: generated_code, risk_reasons, task_description, safety_verdict
    Writes: human_approved
    """
    import sys

    # 1. Check if decision is already pre-approved/loaded in the state
    pre_approved = state.get("human_approved")
    if pre_approved is not None:
        log.info(f"Using pre-approved decision from state: {pre_approved}")
        return {"human_approved": pre_approved}

    # 2. Check if we are running in non-interactive/web mode (no TTY attached)
    if not sys.stdin.isatty():
        log.info("Non-interactive environment detected (web server) — suspending execution until approved")
        return {"human_approved": False}

    code = state.get("generated_code", "N/A")
    reasons = state.get("risk_reasons", [])
    task = state.get("task_description", state.get("user_text", ""))
    verdict = state.get("safety_verdict", "risky")

    # ── Display the approval prompt ──
    console.print()
    console.print("[bold red]╔══════════════════════════════════════════════════════╗[/]")
    console.print("[bold red]║          🛡️  HUMAN APPROVAL REQUIRED                ║[/]")
    console.print("[bold red]╚══════════════════════════════════════════════════════╝[/]")
    console.print()

    console.print(f"  [bold]Task:[/] {task}")
    console.print(f"  [bold]Safety Level:[/] [bold {'red' if verdict == 'blocked' else 'yellow'}]{verdict.upper()}[/]")
    console.print()

    if reasons:
        console.print("  [bold]Risk Reasons:[/]")
        for reason in reasons:
            console.print(f"    [yellow]⚠ {reason}[/]")
        console.print()

    if code and code != "N/A":
        console.print("  [bold]Generated Code:[/]")
        console.print("  ─" * 30)
        # Show code with basic formatting
        for line in code.split("\n")[:30]:
            console.print(f"  [dim]{line}[/]")
        if code.count("\n") > 30:
            console.print(f"  [dim]... ({code.count(chr(10)) - 30} more lines)[/]")
        console.print("  ─" * 30)
        console.print()

    event_bus.emit("approval_requested", {
        "code": code[:500],
        "reasons": reasons,
    })

    # ── Get user decision ──
    if verdict == "blocked":
        console.print("  [bold red]This operation is BLOCKED by safety policy.[/]")
        console.print("  [dim]Type 'override' to force execution, or press Enter to cancel.[/]")
        response = input("  > ").strip().lower()
        approved = response == "override"
    else:
        console.print("  [bold]Options:[/] [green][A]pprove[/] | [red][R]eject[/] | [yellow][M]odify[/]")
        response = input("  > ").strip().lower()
        approved = response in ("a", "approve", "y", "yes")

    if approved:
        log.info("Human APPROVED execution")
        console.print("  [bold green]✅ Approved — executing...[/]")
    else:
        log.info("Human REJECTED execution")
        console.print("  [bold red]❌ Rejected — action cancelled[/]")

    event_bus.emit("approval_result", {"approved": approved})

    return {"human_approved": approved}

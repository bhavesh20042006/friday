"""
Antigravity Entry Point -- Terminal Interface & Autonomous Loop.
Designed for Bhavesh Khullar.
"""

from __future__ import annotations
import sys
import os

# Add root directory to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from antigravity.config import config
from antigravity.ui.terminal_ui import TerminalUI
from antigravity.agent.core_agent import CoreAgent


def main():
    ui = TerminalUI()
    ui.render_banner()
    agent = CoreAgent()

    # If run with command-line arguments, execute once and exit
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        ui.print_user(query)
        response = agent.run(
            query,
            on_thought=ui.print_thought,
            on_tool=ui.print_tool_execution,
            on_tool_res=ui.print_tool_result
        )
        ui.print_friday(response)
        return

    # Interactive REPL Loop
    ui.print_status("Neural bridge engaged. Ready for directives.")
    while True:
        user_input = ui.prompt_input()
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "q"):
            ui.print_status("Shutting down Antigravity core. Standing by, Bhavesh.")
            break

        ui.print_user(user_input)
        response = agent.run(
            user_input,
            on_thought=ui.print_thought,
            on_tool=ui.print_tool_execution,
            on_tool_res=ui.print_tool_result
        )
        ui.print_friday(response)


if __name__ == "__main__":
    main()

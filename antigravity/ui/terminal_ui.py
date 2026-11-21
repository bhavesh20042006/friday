"""
Clean, Minimal Terminal Interface Styled with Harmonious Teal HSL Theme.
Designed for Bhavesh Khullar.
"""

from __future__ import annotations
import sys
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text
from rich.table import Table

from antigravity.config import config


class TerminalUI:
    """
    Renders clean, distraction-free terminal visuals strictly adhering to
    Bhavesh's Teal (HSL: 180, 100%, 50%) aesthetic.
    """

    def __init__(self):
        self.console = Console()
        self.primary_teal = config.PRIMARY_HEX
        self.accent_teal = config.ACCENT_HEX
        self.dim_teal = config.DIM_TEAL_HEX

    def render_banner(self):
        """Displays the sleek Antigravity / FRIDAY header."""
        banner_text = Text()
        banner_text.append("◆ ANTIGRAVITY COGNITIVE CORE\n", style=f"bold {self.primary_teal}")
        banner_text.append("Autonomous Hybrid Intelligence  |  Operator: ", style=self.dim_teal)
        banner_text.append("Bhavesh Khullar\n", style=f"bold {self.accent_teal}")
        banner_text.append("Theme: Harmonious Teal (HSL 180, 100, 50)  |  Mode: LIMITLESS", style=self.dim_teal)

        panel = Panel(
            banner_text,
            border_style=self.dim_teal,
            padding=(1, 2)
        )
        self.console.print(panel)

    def print_user(self, text: str):
        """Render user prompt cleanly."""
        user_header = Text("❯ BHAVESH", style=f"bold {self.accent_teal}")
        self.console.print(user_header)
        self.console.print(f"  {text}\n")

    def print_friday(self, text: str):
        """Render FRIDAY response in markdown with Teal borders."""
        header = Text("◆ F.R.I.D.A.Y.", style=f"bold {self.primary_teal}")
        md = Markdown(text)
        panel = Panel(
            md,
            title=header,
            border_style=self.primary_teal,
            padding=(1, 2)
        )
        self.console.print(panel)

    def print_thought(self, reasoning: str):
        """Render reasoning chain-of-thought."""
        thought_text = Text(f"  ⚡ {reasoning}", style=f"italic {self.dim_teal}")
        self.console.print(thought_text)

    def print_tool_execution(self, tool_name: str, args: dict):
        """Render tool execution event."""
        action_text = Text(f"  [Tool: {tool_name}]", style=f"bold {self.primary_teal}")
        action_text.append(f" args={args}", style=self.dim_teal)
        self.console.print(action_text)

    def print_tool_result(self, result: str):
        """Render tool result summary."""
        preview = result[:200] + "..." if len(result) > 200 else result
        self.console.print(f"  └─ Result: {preview}\n", style=self.dim_teal)

    def print_status(self, message: str):
        self.console.print(f"• {message}", style=self.primary_teal)

    def prompt_input(self) -> str:
        prompt_str = f"[{self.primary_teal}]antigravity>[/{self.primary_teal}] "
        try:
            return self.console.input(prompt_str).strip()
        except (KeyboardInterrupt, EOFError):
            return "exit"

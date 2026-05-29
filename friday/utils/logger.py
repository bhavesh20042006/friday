"""
FRIDAY Utilities — Rich-based structured logging.

Color-coded by subsystem for easy visual scanning:
  🔒 AUTH    = blue
  📝 STT     = cyan
  🧠 BRAIN   = magenta
  🤖 EXEC    = green
  🛡️ SAFETY  = red
  🔊 TTS     = yellow
  🎙️ AUDIO   = white
"""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.theme import Theme

from friday.config import LOG_DIR

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass  # For older Python versions


# ── Custom theme for FRIDAY subsystems ─────────────────────────────
FRIDAY_THEME = Theme({
    "friday.auth": "bold blue",
    "friday.stt": "bold cyan",
    "friday.brain": "bold magenta",
    "friday.exec": "bold green",
    "friday.safety": "bold red",
    "friday.tts": "bold yellow",
    "friday.audio": "bold white",
    "friday.system": "bold bright_white",
    "friday.banner": "bold bright_cyan",
})

console = Console(theme=FRIDAY_THEME, force_terminal=True)

# ── Subsystem prefixes ─────────────────────────────────────────────
SUBSYSTEM_ICONS = {
    "friday.auth": "[AUTH]",
    "friday.stt": "[STT]",
    "friday.brain": "[BRAIN]",
    "friday.exec": "[EXEC]",
    "friday.safety": "[SAFETY]",
    "friday.tts": "[TTS]",
    "friday.audio": "[AUDIO]",
    "friday.system": "[SYS]",
}


def get_logger(subsystem: str) -> logging.Logger:
    """
    Get a logger for a specific FRIDAY subsystem.

    Args:
        subsystem: One of 'auth', 'stt', 'brain', 'exec', 'safety', 'tts', 'audio', 'system'

    Returns:
        Configured logger with rich console + file handlers.
    """
    logger_name = f"friday.{subsystem}" if not subsystem.startswith("friday.") else subsystem
    logger = logging.getLogger(logger_name)

    if logger.handlers:
        return logger  # Already configured

    from friday.config import get_settings
    settings = get_settings()

    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))

    # ── Rich console handler ──
    icon = SUBSYSTEM_ICONS.get(logger_name, "📦")
    rich_handler = RichHandler(
        console=console,
        show_time=True,
        show_path=False,
        markup=True,
        rich_tracebacks=True,
        tracebacks_show_locals=True,
    )
    rich_handler.setFormatter(logging.Formatter(f"{icon} %(message)s"))
    logger.addHandler(rich_handler)

    # ── File handler ──
    log_file = LOG_DIR / f"friday_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s | %(name)-16s | %(levelname)-8s | %(message)s")
    )
    logger.addHandler(file_handler)

    # Prevent propagation to root logger
    logger.propagate = False

    return logger


def print_banner():
    """Print the FRIDAY startup banner."""
    banner = r"""
[friday.banner]
   _____ ____  ___ ____    _ __  __
  |  ___| __ \|_ _|  _ \  / \\ \/ /
  | |_  |  _/ | || | | |/ _ \\  /
  |  _| | |   | || |_| / ___ \/
  |_|   |_|  |___|____/_/   \_\
[/]
  [dim]Hybrid AI Assistant -- v0.1.0[/]
  [dim]Voice-Controlled | Code-Executing | Biometrically Secured[/]
"""
    console.print(banner)

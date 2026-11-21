"""
Short-Term Conversation Context Window for Antigravity.
"""

from __future__ import annotations
from typing import Dict, List, Any
from antigravity.config import config


class ShortTermMemory:
    """Manages active conversational context buffer limited by window size."""

    def __init__(self, window_size: int = None):
        self.window_size = window_size or config.CONTEXT_WINDOW_SIZE
        self.history: List[Dict[str, str]] = []

    def add_user_message(self, message: str):
        self.history.append({"role": "user", "content": message})
        self._trim()

    def add_assistant_message(self, message: str):
        self.history.append({"role": "assistant", "content": message})
        self._trim()

    def _trim(self):
        """Keep only the most recent N turns."""
        max_messages = self.window_size * 2
        if len(self.history) > max_messages:
            self.history = self.history[-max_messages:]

    def get_context_messages(self) -> List[Dict[str, str]]:
        return list(self.history)

    def clear(self):
        self.history.clear()

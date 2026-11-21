"""
Abstract Base Tool for Antigravity Agent.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseTool(ABC):
    """Abstract Base Class for all Antigravity agent tools."""

    name: str = "base_tool"
    description: str = "Base tool description."

    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """Executes the tool logic and returns string or dict result."""
        pass

    def to_dict(self) -> Dict[str, str]:
        return {
            "name": self.name,
            "description": self.description
        }

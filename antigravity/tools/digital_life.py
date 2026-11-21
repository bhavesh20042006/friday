"""
Digital Life API Orchestrator Tool for Antigravity Agent.
Integrates calendar, smart home IoT scenes, and email automation for Bhavesh Khullar.
"""

from __future__ import annotations
from typing import Any, Dict, Optional
from antigravity.tools.base_tool import BaseTool
from friday.executor.tools.api_orchestrator import (
    orchestrate_digital_life_workflow,
    orchestrate_calendar_event,
    orchestrate_smart_home_scene,
    orchestrate_email_action
)


class DigitalLifeTool(BaseTool):
    """Orchestrates composite digital life directives: calendar, smart home IoT scenes, and email."""

    name: str = "digital_life"
    description: str = (
        "Orchestrates composite digital life actions for Operator Bhavesh Khullar. "
        "Capabilities include: calendar scheduling/listing/conflicts, smart home scene activation "
        "(focus_mode, night_security, ambient_relaxation, cinema_mode, all_off), email dispatch/drafting/inbox, "
        "and multi-API composite workflows. Pass {'directive': 'your instruction'} or specific API actions."
    )

    def execute(
        self,
        directive: Optional[str] = None,
        action: Optional[str] = None,
        title: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        scene_name: Optional[str] = None,
        recipient: Optional[str] = None,
        subject: Optional[str] = None,
        body: Optional[str] = None,
        **kwargs
    ) -> Any:
        # 1. If explicit sub-action is specified
        act = (action or "").lower().strip()
        if act in ["calendar", "schedule", "list_calendar", "check_conflicts"]:
            cal_act = "list" if act == "list_calendar" else ("check_conflicts" if act == "check_conflicts" else "schedule")
            return orchestrate_calendar_event(cal_act, title, start_time, end_time, description=kwargs.get("description"))

        if act in ["scene", "smart_home"]:
            return orchestrate_smart_home_scene(scene_name or kwargs.get("scene") or "focus_mode")

        if act in ["email", "send_email", "draft_email", "inbox"]:
            email_act = "list_inbox" if act == "inbox" else ("draft" if act == "draft_email" else "send")
            return orchestrate_email_action(email_act, recipient, subject, body)

        # 2. General directive or composite workflow
        full_directive = directive or kwargs.get("instruction") or kwargs.get("task")
        if not full_directive:
            # Reconstruct from kwargs if any meaningful strings passed
            components = []
            if title or start_time:
                components.append(f"Schedule '{title}' at {start_time}")
            if scene_name:
                components.append(f"Activate scene {scene_name}")
            if recipient or subject:
                components.append(f"Send email to {recipient} with subject '{subject}'")
            full_directive = ", ".join(components) if components else "Execute digital life automation"

        return orchestrate_digital_life_workflow(full_directive)

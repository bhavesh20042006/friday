"""
FRIDAY Event Bus — lightweight pub/sub for inter-module communication.

Events flow between subsystems without tight coupling. Any module can
subscribe to events and react accordingly.

Usage:
    from friday.utils.events import event_bus

    # Subscribe
    @event_bus.on("auth_success")
    def handle_auth(data):
        print(f"Authenticated: {data['speaker_id']}")

    # Publish
    event_bus.emit("auth_success", {"speaker_id": "bhavesh", "confidence": 0.89})
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Callable

from friday.utils.logger import get_logger

log = get_logger("system")


class EventBus:
    """
    Simple synchronous + async event bus for FRIDAY subsystems.

    Supported events:
        - auth_success(speaker_id, confidence)
        - auth_failure(confidence)
        - transcription_complete(text, duration)
        - intent_classified(intent, confidence)
        - code_generated(code, task)
        - safety_verdict(verdict, reasons)
        - approval_requested(code, reasons)
        - approval_result(approved, modified_code)
        - execution_complete(result, duration)
        - execution_error(error, traceback)
        - tts_complete(text, audio_duration)
        - system_ready()
        - system_shutdown()
    """

    def __init__(self):
        self._listeners: dict[str, list[Callable]] = defaultdict(list)
        self._async_listeners: dict[str, list[Callable]] = defaultdict(list)

    def on(self, event: str) -> Callable:
        """Decorator to register a synchronous event listener."""
        def decorator(func: Callable) -> Callable:
            self._listeners[event].append(func)
            return func
        return decorator

    def on_async(self, event: str) -> Callable:
        """Decorator to register an async event listener."""
        def decorator(func: Callable) -> Callable:
            self._async_listeners[event].append(func)
            return func
        return decorator

    def subscribe(self, event: str, callback: Callable):
        """Programmatically subscribe to an event."""
        self._listeners[event].append(callback)

    def subscribe_async(self, event: str, callback: Callable):
        """Programmatically subscribe an async callback to an event."""
        self._async_listeners[event].append(callback)

    def emit(self, event: str, data: dict[str, Any] | None = None):
        """Emit an event synchronously to all registered listeners."""
        data = data or {}
        log.debug(f"Event: [bold]{event}[/bold] → {data}")

        for listener in self._listeners.get(event, []):
            try:
                listener(data)
            except Exception as e:
                log.error(f"Error in listener for '{event}': {e}")

    async def emit_async(self, event: str, data: dict[str, Any] | None = None):
        """Emit an event to both sync and async listeners."""
        data = data or {}
        log.debug(f"Event (async): [bold]{event}[/bold] → {data}")

        # Fire sync listeners
        for listener in self._listeners.get(event, []):
            try:
                listener(data)
            except Exception as e:
                log.error(f"Error in sync listener for '{event}': {e}")

        # Fire async listeners
        for listener in self._async_listeners.get(event, []):
            try:
                await listener(data)
            except Exception as e:
                log.error(f"Error in async listener for '{event}': {e}")

    def clear(self, event: str | None = None):
        """Remove all listeners, optionally for a specific event."""
        if event:
            self._listeners.pop(event, None)
            self._async_listeners.pop(event, None)
        else:
            self._listeners.clear()
            self._async_listeners.clear()


# ── Singleton ──────────────────────────────────────────────────────
event_bus = EventBus()

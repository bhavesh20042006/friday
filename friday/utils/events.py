"""
FRIDAY Event Bus — lightweight pub/sub with thread-safe ring buffer for live UI telemetry streaming.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Any, Callable

from friday.utils.logger import get_logger

log = get_logger("system")


class EventBus:
    """Thread-safe synchronous + async event bus with recent history buffer for SSE streaming."""

    def __init__(self, max_history: int = 300):
        self._listeners: dict[str, list[Callable]] = defaultdict(list)
        self._async_listeners: dict[str, list[Callable]] = defaultdict(list)
        self._lock = threading.Lock()
        self._history: deque[dict[str, Any]] = deque(maxlen=max_history)
        self._seq = 0

    def _record_event(self, event: str, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._seq += 1
            record = {
                "id": self._seq,
                "event": event,
                "timestamp": time.time(),
                "data": data,
            }
            self._history.append(record)
            return record

    def get_recent_events(self, since_id: int = 0, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            items = [e for e in self._history if e["id"] > since_id]
            return items[-max(1, min(300, int(limit))):]

    def on(self, event: str) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._listeners[event].append(func)
            return func
        return decorator

    def on_async(self, event: str) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._async_listeners[event].append(func)
            return func
        return decorator

    def subscribe(self, event: str, callback: Callable):
        self._listeners[event].append(callback)

    def subscribe_async(self, event: str, callback: Callable):
        self._async_listeners[event].append(callback)

    def emit(self, event: str, data: dict[str, Any] | None = None):
        data = data or {}
        self._record_event(event, data)
        log.debug(f"Event: [bold]{event}[/bold] -> {data}")

        for listener in self._listeners.get(event, []):
            try:
                listener(data)
            except Exception as e:
                log.error(f"Error in listener for '{event}': {e}")

    async def emit_async(self, event: str, data: dict[str, Any] | None = None):
        data = data or {}
        self._record_event(event, data)
        log.debug(f"Event (async): [bold]{event}[/bold] -> {data}")

        for listener in self._listeners.get(event, []):
            try:
                listener(data)
            except Exception as e:
                log.error(f"Error in sync listener for '{event}': {e}")

        for listener in self._async_listeners.get(event, []):
            try:
                await listener(data)
            except Exception as e:
                log.error(f"Error in async listener for '{event}': {e}")

    def clear(self, event: str | None = None):
        if event:
            self._listeners.pop(event, None)
            self._async_listeners.pop(event, None)
        else:
            self._listeners.clear()
            self._async_listeners.clear()


# Singleton
event_bus = EventBus()

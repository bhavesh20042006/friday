"""
FRIDAY Event-Driven Reactive Architecture & System Signals Monitor.

Listens to real-time system events:
- File system changes via Watchdog (code modification, data updates)
- System resource events via psutil (system idle, CPU overload, network state)
- Temporal cron ticks (hourly, daily, weekly horizons)
- Error triggers (execution failure, tool exception)

Reactively triggers AGI Core cognitive cycles only when relevant signals
are detected, maximizing autonomy while saving computational resources and token quotas.
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
import socket
import psutil
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent, FileDeletedEvent

from friday.config import PROJECT_ROOT, DATA_DIR
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("events_engine")


class ProjectFileEventHandler(FileSystemEventHandler):
    """Watches workspace files and emits signals for significant changes."""

    def __init__(self, debounce_sec: float = 2.0):
        super().__init__()
        self.debounce_sec = debounce_sec
        self._last_modified: Dict[str, float] = {}

    def _is_ignored(self, path: str) -> bool:
        norm = path.replace("\\", "/")
        ignore_patterns = [
            "__pycache__", ".git", ".pytest_cache", "venv", ".idea",
            "node_modules", "dist", ".system_generated", "agi_core.db",
            "world_model.db", "friday_memory.db", "chroma_db", ".log",
            ".tmp", "site-packages", ".db-wal", ".db-shm"
        ]
        return any(p in norm for p in ignore_patterns)

    def on_modified(self, event):
        try:
            if event.is_directory or self._is_ignored(event.src_path):
                return
            now = time.time()
            last = self._last_modified.get(event.src_path, 0)
            if now - last < self.debounce_sec:
                return
            self._last_modified[event.src_path] = now

            filename = os.path.basename(event.src_path)
            log.info(f"Signal: File modified -> {filename}")
            event_bus.emit("file_modified", {
                "path": event.src_path,
                "filename": filename,
                "timestamp": now
            })
        except Exception:
            pass

    def on_created(self, event):
        try:
            if event.is_directory or self._is_ignored(event.src_path):
                return
            filename = os.path.basename(event.src_path)
            log.info(f"Signal: File created -> {filename}")
            event_bus.emit("file_created", {
                "path": event.src_path,
                "filename": filename,
                "timestamp": time.time()
            })
        except Exception:
            pass


class SystemSignalMonitor:
    """
    Monitors hardware, OS metrics, connectivity, and cron intervals.
    Emits signals to the event bus.
    """

    def __init__(self):
        self._is_running = False
        self._file_observer: Optional[Observer] = None
        self._idle_consecutive_seconds = 0
        self._last_network_state = True
        self._last_hourly_tick = time.time()
        self._last_daily_tick = time.time()

    def start(self):
        """Start the file watcher and background metric monitoring loop."""
        if self._is_running:
            return
        self._is_running = True

        # Start File Watcher
        try:
            handler = ProjectFileEventHandler()
            self._file_observer = Observer()
            # Watch FRIDAY codebase directory specifically (safeguards Windows buffer from node_modules/venv)
            watch_target = PROJECT_ROOT / "friday"
            self._file_observer.schedule(handler, path=str(watch_target), recursive=True)
            self._file_observer.start()
            log.info(f"Watchdog active: Monitoring '{watch_target}' for file events.")
        except Exception as e:
            log.warning(f"Could not start file observer: {e}")

        # Start Async Metrics Loop
        loop = asyncio.get_event_loop()
        loop.create_task(self._metrics_loop())
        log.info("SystemSignalMonitor started.")

    def stop(self):
        """Stop all watchers."""
        self._is_running = False
        if self._file_observer:
            try:
                self._file_observer.stop()
                self._file_observer.join(timeout=2.0)
            except Exception:
                pass
        log.info("SystemSignalMonitor stopped.")

    async def _metrics_loop(self):
        """Asynchronous telemetry & cron loop."""
        while self._is_running:
            try:
                now = time.time()

                # 1. CPU & Memory Telemetry
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent

                # Detect Idle (Opportunity for background self-improvement)
                if cpu < 20.0 and ram < 85.0:
                    self._idle_consecutive_seconds += 10
                    if self._idle_consecutive_seconds == 60:  # exactly 60s idle
                        log.info("Signal: System has entered stable IDLE state (CPU < 20%).")
                        event_bus.emit("system_idle", {"cpu": cpu, "ram": ram, "duration": 60})
                        try:
                            from friday.brain.world_model import get_world_model
                            get_world_model().ingest_event_stream("iot", "system_monitor", {"title": "System Entered Stable Idle State", "cpu": cpu, "ram": ram})
                        except Exception:
                            pass
                else:
                    self._idle_consecutive_seconds = 0

                # Detect System Strain
                if cpu > 85.0 or ram > 90.0:
                    event_bus.emit("system_strain", {"cpu": cpu, "ram": ram})
                    try:
                        from friday.brain.world_model import get_world_model
                        get_world_model().ingest_event_stream("iot", "system_monitor", {"title": "System Strain Detected", "cpu": cpu, "ram": ram})
                    except Exception:
                        pass

                # 2. Network Connectivity Signal
                is_online = self._check_internet()
                if is_online != self._last_network_state:
                    self._last_network_state = is_online
                    signal_name = "network_online" if is_online else "network_offline"
                    log.info(f"Signal: Network state changed -> {signal_name}")
                    event_bus.emit(signal_name, {"timestamp": now})
                    try:
                        from friday.brain.world_model import get_world_model
                        get_world_model().ingest_event_stream("iot", "network_monitor", {"title": f"Network State Transition: {signal_name}", "is_online": is_online})
                    except Exception:
                        pass

                # 3. Cron Horizon Ticks (Hourly, Daily)
                if now - self._last_hourly_tick >= 3600:
                    self._last_hourly_tick = now
                    log.info("Signal: Cron Horizon Tick -> cron_hourly")
                    event_bus.emit("cron_hourly", {"timestamp": now})
                    try:
                        from friday.brain.world_model import get_world_model
                        get_world_model().ingest_event_stream("iot", "cron_engine", {"title": "Hourly Cron Horizon Triggered"})
                    except Exception:
                        pass

                if now - self._last_daily_tick >= 86400:
                    self._last_daily_tick = now
                    log.info("Signal: Cron Horizon Tick -> cron_daily")
                    event_bus.emit("cron_daily", {"timestamp": now})
                    try:
                        from friday.brain.world_model import get_world_model
                        get_world_model().ingest_event_stream("iot", "cron_engine", {"title": "Daily Cron Horizon Triggered"})
                    except Exception:
                        pass

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.debug(f"Metrics monitor loop exception: {e}")

            await asyncio.sleep(10)

    @staticmethod
    def _check_internet(host="8.8.8.8", port=53, timeout=1.5) -> bool:
        """Quick socket check for connectivity."""
        try:
            socket.setdefaulttimeout(timeout)
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((host, port))
            s.close()
            return True
        except Exception:
            return False


class SignalReactor:
    """
    Subscribes to system signals and reactively invokes AGI Core cognitive cycles.
    Includes rate-limiting/cooldown to protect token quotas.
    """

    def __init__(self, cooldown_seconds: int = 90):
        self.cooldown_seconds = cooldown_seconds
        self._last_cycle_time = 0.0
        self._pending_signal: Optional[Dict[str, Any]] = None
        self._setup_subscriptions()

    def _setup_subscriptions(self):
        """Register listeners on event_bus."""
        event_bus.subscribe("system_idle", self._on_system_idle)
        event_bus.subscribe("cron_hourly", self._on_cron_hourly)
        event_bus.subscribe("file_modified", self._on_file_modified)
        event_bus.subscribe("execution_error", self._on_execution_error)

    def _can_fire(self) -> bool:
        return (time.time() - self._last_cycle_time) >= self.cooldown_seconds

    def _on_system_idle(self, data: Dict[str, Any]):
        """Trigger autonomous progress when host machine is unburdened."""
        if not self._can_fire():
            return
        log.info("Reactor: System idle detected. Dispatching autonomous cognitive cycle...")
        self._trigger_reactive_cycle(reason="Host system idle (CPU < 20%): Autonomous self-optimization cycle")

    def _on_cron_hourly(self, data: Dict[str, Any]):
        """Advance hourly meta-goals."""
        if not self._can_fire():
            return
        log.info("Reactor: Hourly cron signal. Reviewing meta-horizon goals...")
        self._trigger_reactive_cycle(reason="Hourly Horizon Review: Advance pending milestones")

    def _on_file_modified(self, data: Dict[str, Any]):
        """Respond to significant file edits."""
        fn = data.get("filename", "")
        # If a core file was edited, inspect it if cooldown allows
        if fn.endswith(".py") and any(k in fn for k in ["core", "brain", "agent", "tool"]):
            if self._can_fire():
                self._trigger_reactive_cycle(reason=f"Code change detected in '{fn}': Verify syntax and integrity")

    def _on_execution_error(self, data: Dict[str, Any]):
        """Trigger self-healing upon errors."""
        err = data.get("error", "Unknown execution failure")
        log.warning(f"Reactor: Execution error intercepted: '{err[:80]}'. Triggering self-healing...")
        self._trigger_reactive_cycle(reason=f"Self-Healing Trigger: Fix error '{err[:100]}'")

    def _trigger_reactive_cycle(self, reason: str):
        self._last_cycle_time = time.time()
        try:
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self._run_async_cycle(reason))
            except RuntimeError:
                import threading
                threading.Thread(
                    target=lambda: asyncio.run(self._run_async_cycle(reason)),
                    daemon=True,
                    name="ReactiveCycleThread"
                ).start()
        except Exception as e:
            log.error(f"Failed to launch reactive cycle: {e}")

    async def _run_async_cycle(self, reason: str):
        from friday.brain.agi_core import get_agi_core
        core = get_agi_core()
        try:
            log.info(f"--- Reactively Launching Cognitive Cycle: [{reason}] ---")
            await core.run_cycle(goal_override=reason)
        except Exception as err:
            log.error(f"Reactive cycle failed: {err}")


# Singletons
_signal_monitor: Optional[SystemSignalMonitor] = None
_signal_reactor: Optional[SignalReactor] = None


def start_events_engine():
    """Start the event signals monitor and the reactive cycle trigger."""
    global _signal_monitor, _signal_reactor
    if _signal_monitor is None:
        _signal_monitor = SystemSignalMonitor()
        _signal_monitor.start()
    if _signal_reactor is None:
        _signal_reactor = SignalReactor()
    log.info("FRIDAY Event-Driven Architecture online ✓")


def stop_events_engine():
    """Stop the event-driven system."""
    global _signal_monitor
    if _signal_monitor:
        _signal_monitor.stop()
        _signal_monitor = None
    log.info("FRIDAY Event-Driven Architecture stopped.")

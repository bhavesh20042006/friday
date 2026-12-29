"""
FRIDAY Persistent Server Watchdog Supervisor.

Keeps the F.R.I.D.A.Y. FastAPI dashboard server continuously alive in the
background outside any transient IDE/chat task runner, automatically
restarting on crashes or unresponsiveness while preventing duplicate instances.
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOG_DIR = DATA_DIR / "logs"
PID_FILE = DATA_DIR / "friday_watchdog.pid"
STOP_FILE = DATA_DIR / "friday_server.stop"
BOOT_LOG = LOG_DIR / "server_boot.log"
WATCHDOG_LOG = LOG_DIR / "watchdog.log"

MAX_LOG_BYTES = 5 * 1024 * 1024  # 5 MB rotation threshold


def _ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _rotate_if_needed(path: Path) -> None:
    try:
        if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
            rotated = path.with_suffix(path.suffix + ".1")
            if rotated.exists():
                rotated.unlink()
            path.rename(rotated)
    except Exception:
        pass


def _log(msg: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    line = f"[{_ts()}] [WATCHDOG] {msg}\n"
    try:
        _rotate_if_needed(WATCHDOG_LOG)
        with open(WATCHDOG_LOG, "a", encoding="utf-8", errors="replace") as f:
            f.write(line)
    except Exception:
        pass


def _is_pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            import ctypes
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not handle:
                return False
            try:
                exit_code = ctypes.c_ulong()
                if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return exit_code.value == 259  # STILL_ACTIVE
                return False
            finally:
                ctypes.windll.kernel32.CloseHandle(handle)
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _health_ok(port: int, timeout: float = 3.0) -> bool:
    url = f"http://127.0.0.1:{port}/api/health"
    try:
        with _NO_PROXY_OPENER.open(url, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def _terminate_child(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=8)
    except Exception:
        pass
    if proc.poll() is None or sys.platform == "win32":
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                    capture_output=True,
                    timeout=8,
                )
            else:
                proc.kill()
        except Exception:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description="FRIDAY Persistent Dashboard Watchdog")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # Clear stale stop flag from previous stop_friday.bat run
    if STOP_FILE.exists():
        try:
            STOP_FILE.unlink()
        except Exception:
            pass

    # Prevent duplicate watchdog instances
    if PID_FILE.exists():
        try:
            existing_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            if existing_pid != os.getpid() and _is_pid_running(existing_pid):
                _log(f"Watchdog already running (PID {existing_pid}). Exiting duplicate launch.")
                return 0
        except Exception:
            pass

    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")

    # Handle termination signals cleanly
    stop_requested = False

    def _handle_signal(signum, frame):
        nonlocal stop_requested
        stop_requested = True

    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    venv_python = PROJECT_ROOT / "venv" / "Scripts" / "python.exe"
    python_exe = str(venv_python if venv_python.exists() else Path(sys.executable))

    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    backoff = 2
    child: subprocess.Popen | None = None

    _log(f"Supervisor started (PID {os.getpid()}) guarding http://{args.host}:{args.port}")

    try:
        while not stop_requested and not STOP_FILE.exists():
            # If something else is already serving /api/health, wait until it stops
            if _health_ok(args.port, timeout=2.0):
                _log(f"Existing FRIDAY server already healthy on port {args.port}; monitoring...")
                while not stop_requested and not STOP_FILE.exists() and _health_ok(args.port, timeout=3.0):
                    time.sleep(15)
                continue

            cmd = [
                python_exe,
                "-m",
                "friday",
                "dashboard",
                "--host",
                args.host,
                "--port",
                str(args.port),
                "--no-browser",
            ]
            _log(f"Starting FRIDAY server: {' '.join(cmd)}")
            start_ts = time.time()
            _rotate_if_needed(BOOT_LOG)
            with open(BOOT_LOG, "a", encoding="utf-8", errors="replace") as log_f:
                child = subprocess.Popen(
                    cmd,
                    cwd=str(PROJECT_ROOT),
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    creationflags=creation_flags,
                )

            # Grace period for model/graph startup before health polling
            became_healthy = False
            startup_deadline = time.time() + 90
            while child.poll() is None and time.time() < startup_deadline:
                if stop_requested or STOP_FILE.exists():
                    break
                if _health_ok(args.port, timeout=2.0):
                    _log(f"FRIDAY server healthy (child PID {child.pid}).")
                    became_healthy = True
                    backoff = 2
                    break
                time.sleep(2)

            unhealthy_streak = 0
            while child.poll() is None and not stop_requested and not STOP_FILE.exists():
                time.sleep(20)
                if stop_requested or STOP_FILE.exists():
                    break
                if _health_ok(args.port, timeout=5.0):
                    if not became_healthy:
                        _log(f"FRIDAY server healthy (child PID {child.pid}).")
                        became_healthy = True
                        backoff = 2
                    unhealthy_streak = 0
                else:
                    unhealthy_streak += 1
                    _log(f"Health probe missed ({unhealthy_streak}/3) for PID {child.pid}.")
                    if unhealthy_streak >= 3:
                        _log(f"FRIDAY server unresponsive for 60s; restarting PID {child.pid}...")
                        _terminate_child(child)
                        break

            if stop_requested or STOP_FILE.exists():
                _log("Stop requested; shutting down FRIDAY server...")
                _terminate_child(child)
                break

            rc = child.poll()
            uptime = time.time() - start_ts
            _log(f"FRIDAY server exited (code={rc}, uptime={uptime:.1f}s). Restarting in {backoff}s...")
            time.sleep(backoff)
            backoff = 2 if uptime > 60 else min(backoff * 2, 30)
    finally:
        _terminate_child(child)
        try:
            if PID_FILE.exists() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
                PID_FILE.unlink()
        except Exception:
            pass
        _log("Supervisor stopped cleanly.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

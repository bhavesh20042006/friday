"""
FRIDAY Full-Stack App & Game Studio + Managed Dev Server Engine.

Gives FRIDAY Antigravity-exceeding engineering capabilities:
  - Build complete multi-file React+Vite, FastAPI, or HTML5 Web Apps
  - Build complete 60FPS playable HTML5 Canvas, Three.js 3D, or Pygame Games
  - Autonomous multi-file synthesis via OmniProviderPool when explicit files aren't given
  - Syntax validation, npm build verification, and live Playwright gameplay/UI verification
  - Persistent background Dev Server Manager (start, stop, list, read logs, auto free ports)
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List

from smolagents import tool

from friday.config import DATA_DIR, PROJECT_ROOT
from friday.executor.tools.filesystem import _is_safe_path
from friday.utils.logger import get_logger

log = get_logger("app_builder")

PROJECTS_DIR = PROJECT_ROOT / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

DEVSERVERS_DIR = DATA_DIR / "devservers"
DEVSERVERS_DIR.mkdir(parents=True, exist_ok=True)
DEVSERVERS_FILE = DEVSERVERS_DIR / "registry.json"

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_DEVSERVER_PROCS: Dict[str, subprocess.Popen] = {}


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", (name or "project").strip()).strip("_").lower()
    return slug or f"project_{int(time.time())}"


def _find_free_port(preferred: int = 0) -> int:
    if preferred and preferred > 1024:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", preferred)) != 0:
                return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _is_pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            import ctypes
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            try:
                code = ctypes.c_ulong()
                if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                    return code.value == 259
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


def _load_devservers() -> Dict[str, Dict[str, Any]]:
    if not DEVSERVERS_FILE.exists():
        return {}
    try:
        data = json.loads(DEVSERVERS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_devservers(data: Dict[str, Dict[str, Any]]) -> None:
    DEVSERVERS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _probe_http(url: str, timeout: float = 1.5) -> bool:
    try:
        with _NO_PROXY_OPENER.open(url, timeout=timeout) as resp:
            return 200 <= resp.status < 500
    except Exception:
        return False


def _strip_json_fence(raw: str) -> str:
    txt = (raw or "").strip()
    if txt.startswith("```json"):
        txt = txt[7:]
    elif txt.startswith("```"):
        txt = txt.split("\n", 1)[1] if "\n" in txt else txt[3:]
    if txt.endswith("```"):
        txt = txt[:-3]
    return txt.strip()


def _parse_files_json_response(raw: str) -> Dict[str, str]:
    """Extract multi-file project maps from <<<FILE: path>>> blocks, JSON objects, or fenced headings."""
    text = (raw or "").strip()

    # 1. Preferred zero-escape marker format: <<<FILE: relative/path>>> ... <<<END_FILE>>>
    marker_files: Dict[str, str] = {}
    pattern = re.compile(
        r"<<<FILE:\s*([^\r\n>]+?)\s*>>>\r?\n(.*?)(?:<<<END_FILE>>>|(?=<<<FILE:\s*[^\r\n>]+?\s*>>>)|\Z)",
        re.DOTALL,
    )
    for m in pattern.finditer(text):
        rel = m.group(1).strip().strip("`\"'")
        body = m.group(2)
        if body.endswith("\n") and not body.endswith("\n\n"):
            pass
        if rel:
            marker_files[rel] = body.strip("\r\n") + "\n"
    if marker_files:
        return marker_files

    # 2. JSON object fallback
    cleaned = _strip_json_fence(text)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict) and parsed:
            return {str(k): str(v) for k, v in parsed.items() if k and v is not None}
    except Exception:
        pass
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            if isinstance(parsed, dict) and parsed:
                return {str(k): str(v) for k, v in parsed.items() if k and v is not None}
        except Exception:
            pass

    # 3. Markdown filepath heading + fenced code block fallback
    fence_files: Dict[str, str] = {}
    heading_re = re.compile(
        r"(?:^|\n)(?:#{1,4}\s*|\*\*|File:\s*)`?([A-Za-z0-9_./-]+\.[A-Za-z0-9]+)`?\*{0,2}\s*\r?\n```[a-zA-Z0-9_-]*\r?\n(.*?)```",
        re.DOTALL,
    )
    for hm in heading_re.finditer(text):
        rel = hm.group(1).strip()
        if rel and "/" not in rel or not rel.startswith("http"):
            fence_files[rel] = hm.group(2)
    if fence_files:
        return fence_files

    raise RuntimeError("Failed to parse synthesized project files from LLM response.")


def _load_rules_snippet() -> str:
    try:
        from friday.executor.tools.skills_workflows import load_active_rules_text
        rules = load_active_rules_text()
        return f"\n\nACTIVE PROJECT RULES TO OBEY:\n{rules}\n" if rules else ""
    except Exception:
        return ""


def _ensure_vite_support_files(project_dir: Path, written: List[str]) -> List[str]:
    """Ensure React+Vite projects have valid tsconfig/vite.config if LLM focused on app components."""
    added: List[str] = []
    if not (project_dir / "package.json").exists():
        return added
    if not (project_dir / "vite.config.ts").exists() and not (project_dir / "vite.config.js").exists():
        cfg = (
            "import { defineConfig } from 'vite';\n"
            "import react from '@vitejs/plugin-react';\n\n"
            "export default defineConfig({ plugins: [react()] });\n"
        )
        (project_dir / "vite.config.ts").write_text(cfg, encoding="utf-8")
        added.append("vite.config.ts")
    if not (project_dir / "tsconfig.json").exists():
        tsc = json.dumps(
            {
                "compilerOptions": {
                    "target": "ES2020",
                    "useDefineForClassFields": True,
                    "lib": ["ES2020", "DOM", "DOM.Iterable"],
                    "module": "ESNext",
                    "skipLibCheck": True,
                    "moduleResolution": "bundler",
                    "allowImportingTsExtensions": True,
                    "isolatedModules": True,
                    "noEmit": True,
                    "jsx": "react-jsx",
                    "strict": False,
                },
                "include": ["src"],
            },
            indent=2,
        )
        (project_dir / "tsconfig.json").write_text(tsc, encoding="utf-8")
        added.append("tsconfig.json")
    return added


def _synthesize_project_files(project_kind: str, tech: str, name: str, description: str) -> Dict[str, str]:
    """Use FRIDAY Unlimited Execution Engine to synthesize a complete multi-file app or game (zero token cap)."""
    from friday.executor.unlimited import generate_unlimited
    from friday.utils.events import event_bus

    event_bus.emit("project_synthesis_start", {"name": name, "kind": project_kind, "tech": tech})

    if project_kind == "game":
        if tech == "threejs-3d":
            tech_guidance = (
                "Requirements for a 10/10 playable Three.js 3D WebGL game:\n"
                "- Include index.html, styles.css, main.js (ES module), README.md.\n"
                "- Use <script type=\"module\"> importing Three.js from 'https://unpkg.com/three@0.160.0/build/three.module.js' with try/catch fallback to a native 2D/3D projected canvas renderer so it NEVER crashes or stays blank if offline.\n"
                "- Render lighting, stars/environment, 3D player + targets + HUD overlay immediately on load (never wait on hidden menu for first frame).\n"
                "- Smooth requestAnimationFrame delta-time loop, keyboard/mouse controls, start overlay, pause (P), score/lives, restart, zero console errors."
            )
        else:
            tech_guidance = (
                "Requirements for a 10/10 playable game:\n"
                "- Complete multi-file structure (index.html, styles.css, engine.js, game.js, README.md) OR (main.py for pygame).\n"
                "- Smooth 60FPS requestAnimationFrame loop with delta-time physics.\n"
                "- Responsive keyboard/mouse controls, start screen, pause (P/Esc), game-over + instant restart, live HUD score/combo/lives, localStorage high score.\n"
                "- Ensure the initial frame renders rich visible graphics onto <canvas> immediately on load (even on title/start state) so canvas is never blank.\n"
                "- In index.html, load local scripts cleanly (zero external CDN dependencies).\n"
                "- Procedural Web Audio API synthesized sound effects (gracefully gated on first user gesture so console has ZERO errors).\n"
                "- Zero placeholders, zero TODOs, zero external broken image URLs."
            )
    elif tech == "react-vite":
        tech_guidance = (
            "Requirements for a complete React + Vite + TypeScript app:\n"
            "- Include package.json (react, react-dom, vite, @vitejs/plugin-react, typescript, lucide-react, plus @types/react, @types/react-dom in devDependencies), vite.config.ts, tsconfig.json, index.html, src/main.tsx, src/App.tsx, src/index.css, and modular src/components/*.\n"
            "- Include polished dark/modern responsive UI, interactive client state, persistence via localStorage, and clean TypeScript types.\n"
            "- Zero placeholders, zero TODOs."
        )
    else:
        tech_guidance = (
            "Requirements for a complete modular app:\n"
            "- Include clean entry point (index.html + styles.css + app.js, or main.py + static/index.html for FastAPI).\n"
            "- Interactive, polished UI with responsive layout, localStorage persistence, error handling, and clean styling.\n"
            "- Zero placeholders, zero TODOs."
        )

    prompt = (
        f"Build a complete, production-ready {project_kind.upper()} project named '{name}' using stack '{tech}'.\n"
        f"SPECIFICATION:\n{description}\n\n"
        f"{tech_guidance}"
        f"{_load_rules_snippet()}\n\n"
        "OUTPUT FORMAT (CRITICAL — emit every file verbatim with ZERO JSON escaping issues):\n"
        "<<<FILE: index.html>>>\n"
        "<!DOCTYPE html>...\n"
        "<<<END_FILE>>>\n"
        "<<<FILE: styles.css>>>\n"
        "...\n"
        "<<<END_FILE>>>\n"
    )
    raw = generate_unlimited(
        [
            {"role": "system", "content": "You are FRIDAY Master Software & Game Architect in UNLIMITED mode. Output every file completely using <<<FILE: relative/path>>> ... <<<END_FILE>>> markers with zero omissions or truncation."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.35,
        max_chunks=0,
    )
    return _parse_files_json_response(raw)


def _collect_project_files(project_dir: Path, max_total_chars: int = 80000) -> Dict[str, str]:
    """Read source files inside project_dir (excluding node_modules/dist) for repair or upgrade passes."""
    files: Dict[str, str] = {}
    used = 0
    for p in sorted(project_dir.rglob("*")):
        if not p.is_file():
            continue
        if any(part in ("node_modules", "dist", ".git", "__pycache__") for part in p.parts):
            continue
        if p.name == ".friday_project.json":
            continue
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if used + len(txt) > max_total_chars:
            continue
        files[p.relative_to(project_dir).as_posix()] = txt
        used += len(txt)
    return files


def _repair_or_upgrade_files(
    project_dir: Path,
    project_kind: str,
    tech: str,
    description: str,
    directive: str,
) -> List[str]:
    """Feed current project files + errors or upgrade directive into Unlimited Engine and write patched files."""
    from friday.executor.unlimited import generate_unlimited

    current_files = _collect_project_files(project_dir)
    blocks = "\n".join(f"<<<FILE: {k}>>>\n{v}\n<<<END_FILE>>>" for k, v in current_files.items())
    prompt = (
        f"Project: {project_dir.name} ({project_kind} / {tech})\n"
        f"Original Spec: {description}{_load_rules_snippet()}\n\n"
        f"CURRENT FILES:\n{blocks}\n\n"
        f"DIRECTIVE TO APPLY:\n{directive}\n\n"
        "Emit ONLY updated or newly created files using <<<FILE: relative/path>>> ... <<<END_FILE>>> blocks with FULL file contents."
    )
    raw = generate_unlimited(
        [
            {"role": "system", "content": "You are FRIDAY Master Software & Game Repair/Upgrade Architect. Output ONLY complete updated files using <<<FILE: relative/path>>> ... <<<END_FILE>>> markers."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_chunks=0,
    )
    patch_map = _parse_files_json_response(raw)
    return _write_project_files(project_dir, patch_map)


def _write_project_files(project_dir: Path, files_map: Dict[str, str]) -> List[str]:
    from friday.utils.events import event_bus

    written: List[str] = []
    for rel_path, content in files_map.items():
        clean_rel = rel_path.lstrip("/\\").replace("..", "")
        target = (project_dir / clean_rel).resolve()
        if not target.is_relative_to(project_dir.resolve()):
            raise PermissionError(f"Unsafe project file path rejected: {rel_path}")
        if target.suffix == ".py":
            ast.parse(content)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(clean_rel)
    if (project_dir / "package.json").exists():
        written.extend(_ensure_vite_support_files(project_dir, written))
    event_bus.emit("project_files_written", {"project": project_dir.name, "files": written})
    return written


def _start_dev_server_internal(project_dir: Path, command: str = "", port: int = 0) -> Dict[str, Any]:
    # Stop any stale/previous server already serving this same project_dir so each project has one clean server
    existing = _load_devservers()
    for old_sid, old_info in list(existing.items()):
        if Path(old_info.get("project_dir", "")).name == project_dir.name:
            try:
                stop_dev_server(old_sid)
            except Exception:
                pass

    chosen_port = _find_free_port(port)
    server_id = f"{project_dir.name}_{chosen_port}"
    log_path = DATA_DIR / "logs" / f"devserver_{server_id}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    cmd_str = command.strip()
    if not cmd_str:
        pkg = project_dir / "package.json"
        if (project_dir / "dist" / "index.html").exists():
            py = str(PROJECT_ROOT / "venv" / "Scripts" / "python.exe")
            if not Path(py).exists():
                py = sys.executable
            cmd_str = f'"{py}" -m http.server {chosen_port} --bind 127.0.0.1 --directory "{project_dir / "dist"}"'
        elif pkg.exists():
            cmd_str = f"npm run dev -- --port {chosen_port} --host 127.0.0.1"
        elif (project_dir / "main.py").exists() and "fastapi" in (project_dir / "main.py").read_text(encoding="utf-8", errors="ignore").lower():
            py = str(PROJECT_ROOT / "venv" / "Scripts" / "python.exe")
            if not Path(py).exists():
                py = sys.executable
            cmd_str = f'"{py}" -m uvicorn main:app --host 127.0.0.1 --port {chosen_port}'
        else:
            py = str(PROJECT_ROOT / "venv" / "Scripts" / "python.exe")
            if not Path(py).exists():
                py = sys.executable
            cmd_str = f'"{py}" -m http.server {chosen_port} --bind 127.0.0.1 --directory "{project_dir}"'

    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    with open(log_path, "a", encoding="utf-8", errors="replace") as log_f:
        proc = subprocess.Popen(
            cmd_str,
            cwd=str(project_dir),
            shell=True,
            stdout=log_f,
            stderr=subprocess.STDOUT,
            creationflags=creation_flags,
        )
    _DEVSERVER_PROCS[server_id] = proc

    url = f"http://127.0.0.1:{chosen_port}"
    deadline = time.time() + 18.0
    ready = False
    while time.time() < deadline and proc.poll() is None:
        if _probe_http(url, timeout=1.0):
            ready = True
            break
        time.sleep(0.5)

    reg = _load_devservers()
    entry = {
        "server_id": server_id,
        "project": project_dir.name,
        "project_dir": str(project_dir),
        "command": cmd_str,
        "port": chosen_port,
        "url": url,
        "pid": proc.pid,
        "log_file": str(log_path),
        "started_at": time.time(),
        "ready": ready,
    }
    reg[server_id] = entry
    _save_devservers(reg)
    return entry


@tool
def start_dev_server(project_dir: str, command: str = "", port: int = 0) -> str:
    """
    Launch a background local preview/dev server for any built app or game inside the workspace.
    Automatically detects Vite/React, FastAPI, or static HTML5 apps/games and picks an open port.

    Args:
        project_dir: Folder path (e.g. 'projects/my_game' or 'projects/my_app').
        command: Optional custom startup command. Leave empty for smart auto-detection.
        port: Optional TCP port (0 picks an available ephemeral port automatically).

    Returns:
        JSON status with server_id, live URL, PID, and readiness status.
    """
    p = Path(project_dir)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    p = p.resolve()
    if not _is_safe_path(p) or not p.exists() or not p.is_dir():
        return f"Error: Invalid or unauthorized project directory: {project_dir}"

    entry = _start_dev_server_internal(p, command=command, port=int(port))
    return json.dumps(entry, indent=2)


@tool
def stop_dev_server(server_id: str) -> str:
    """
    Stop a running background dev server by its server_id (or 'all' to stop every dev server).

    Args:
        server_id: Server ID returned by start_dev_server / list_dev_servers, or 'all'.

    Returns:
        Confirmation message.
    """
    reg = _load_devservers()
    targets = list(reg.keys()) if server_id == "all" else ([server_id] if server_id in reg else [])
    if not targets:
        return f"No dev server found matching '{server_id}'."

    stopped = []
    for sid in targets:
        info = reg[sid]
        pid = int(info.get("pid", 0))
        proc = _DEVSERVER_PROCS.pop(sid, None)
        if pid and _is_pid_alive(pid):
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, timeout=8)
            else:
                os.kill(pid, 9)
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        if proc:
            try:
                proc.wait(timeout=2)
            except Exception:
                pass
        stopped.append(sid)
        reg.pop(sid, None)
    _save_devservers(reg)
    return f"Stopped dev server(s): {', '.join(stopped)}"


@tool
def list_dev_servers() -> str:
    """
    List all active background preview/dev servers started by FRIDAY with live liveness status.

    Returns:
        JSON array of running dev servers and their URLs.
    """
    reg = _load_devservers()
    active: Dict[str, Dict[str, Any]] = {}
    for sid, info in reg.items():
        pid = int(info.get("pid", 0))
        alive = _is_pid_alive(pid)
        if alive:
            info["alive"] = True
            info["ready"] = _probe_http(info.get("url", ""), timeout=1.0)
            active[sid] = info
    if len(active) != len(reg):
        _save_devservers(active)
    return json.dumps(list(active.values()), indent=2)


@tool
def build_web_app(
    app_name: str,
    description: str,
    stack: str = "react-vite",
    files_json: str = "",
    install_and_build: bool = True,
    launch_preview: bool = True,
) -> str:
    """
    Build a complete multi-file Web Application under projects/<app_name>/.
    Supports 'react-vite', 'fastapi-fullstack', or 'html5-app'. Automatically writes files,
    validates syntax, runs npm install & production build (if react-vite), optionally starts
    a live preview server, audits the running app in Chromium, and saves an artifact report.

    Args:
        app_name: Folder name under projects/ (e.g. 'workout_tracker').
        description: Full functional and visual specification for the app.
        stack: 'react-vite', 'fastapi-fullstack', or 'html5-app'.
        files_json: Optional JSON map {"relative/path": "file content"}. Leave empty to synthesize automatically.
        install_and_build: Run npm install && npm run build for Vite projects.
        launch_preview: Start a background preview server and run live Chromium verification.

    Returns:
        Build report with created files, build output, live preview URL, and verification status.
    """
    slug = _slugify(app_name)
    project_dir = PROJECTS_DIR / slug
    project_dir.mkdir(parents=True, exist_ok=True)

    try:
        if files_json.strip():
            raw_map = json.loads(files_json)
            files_map = {str(k): str(v) for k, v in raw_map.items()}
        else:
            files_map = _synthesize_project_files("app", stack, slug, description)

        written = _write_project_files(project_dir, files_map)
    except Exception as e:
        return f"App generation failed for '{slug}': {e}"

    manifest = {
        "name": slug,
        "kind": "app",
        "stack": stack,
        "description": description,
        "files": written,
        "updated_at": time.time(),
    }
    (project_dir / ".friday_project.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    build_log = "Build skipped"
    build_ok = True

    def _run_vite_build() -> tuple[bool, str]:
        if not (install_and_build and (project_dir / "package.json").exists()):
            return True, "Build skipped"
        try:
            install_proc = subprocess.run(
                "npm install --no-audit --no-fund",
                cwd=str(project_dir),
                shell=True,
                capture_output=True,
                text=True,
                timeout=300,
                encoding="utf-8",
                errors="replace",
            )
            if install_proc.returncode != 0:
                return False, f"npm install failed:\n{install_proc.stderr[-2500:]}"
            build_proc = subprocess.run(
                "npm run build",
                cwd=str(project_dir),
                shell=True,
                capture_output=True,
                text=True,
                timeout=180,
                encoding="utf-8",
                errors="replace",
            )
            ok = build_proc.returncode == 0
            out = (build_proc.stdout + "\n" + build_proc.stderr).strip()[-3000:]
            return ok, out
        except Exception as exc:
            return False, f"Build error: {exc}"

    build_ok, build_log = _run_vite_build()

    # Autonomous self-healing build repair loop when LLM synthesized the project
    if not build_ok and not files_json.strip():
        for heal_try in range(1, 3):
            try:
                _repair_or_upgrade_files(
                    project_dir,
                    "app",
                    stack,
                    description,
                    f"Fix this build failure (attempt {heal_try}):\n{build_log}",
                )
                build_ok, build_log = _run_vite_build()
                if build_ok:
                    break
            except Exception:
                break

    preview_info = None
    audit_report = ""
    if launch_preview and build_ok and (
        (project_dir / "index.html").exists()
        or (project_dir / "dist" / "index.html").exists()
        or (project_dir / "main.py").exists()
    ):
        for verify_try in range(1, 3 if not files_json.strip() else 2):
            preview_info = _start_dev_server_internal(project_dir)

            if not preview_info.get("ready"):
                break
            try:
                from friday.executor.tools.agentic_browser import verify_interactive_app
                audit_report = verify_interactive_app(preview_info["url"], check_canvas=False)
                if "Verification: PASSED" in audit_report or files_json.strip():
                    break
                # Self-heal runtime/console/HTTP error found in live Chromium audit
                stop_dev_server(preview_info["server_id"])
                _repair_or_upgrade_files(
                    project_dir,
                    "app",
                    stack,
                    description,
                    f"Fix all console/page/HTTP errors reported by headless Chromium verification:\n{audit_report}",
                )
                if install_and_build and (project_dir / "package.json").exists():
                    build_ok, build_log = _run_vite_build()
            except Exception as ae:
                audit_report = f"Browser audit skipped: {ae}"
                break

    all_written = list(_collect_project_files(project_dir).keys()) or written
    summary_md = (
        f"# App Built: {slug} ({stack})\n\n"
        f"- **Directory:** `projects/{slug}`\n"
        f"- **Files ({len(all_written)}):** {', '.join(all_written[:25])}\n"
        f"- **Build Status:** {'PASSED' if build_ok else 'FAILED'}\n"
        f"- **Live URL:** {preview_info['url'] if preview_info else 'Not launched'}\n\n"
        f"## Build Output\n```\n{build_log}\n```\n\n"
        f"{audit_report}"
    )
    try:
        from friday.executor.tools.verification import save_artifact
        save_artifact(
            filename=f"app_{slug}.md",
            content=summary_md,
            artifact_type="walkthrough",
            summary=f"App '{slug}' ({stack}) {'ready' if build_ok else 'build failed'}",
        )
    except Exception:
        pass
    return summary_md


@tool
def build_game(
    game_name: str,
    description: str,
    engine: str = "html5-canvas",
    files_json: str = "",
    verify_gameplay: bool = True,
    launch_preview: bool = True,
) -> str:
    """
    Build a complete, playable 2D/3D Game under projects/<game_name>/.
    Supports 'html5-canvas', 'threejs-3d', or 'pygame'. Automatically generates or writes
    game files, launches a live local game server, runs headless Chromium gameplay verification
    (simulated keyboard controls + non-blank canvas check + zero console errors), self-heals
    any render/console flaws automatically, and saves a walkthrough artifact.

    Args:
        game_name: Folder name under projects/ (e.g. 'neon_space_shooter').
        description: Game mechanics, controls, visual aesthetic, scoring, and levels.
        engine: 'html5-canvas', 'threejs-3d', or 'pygame'.
        files_json: Optional JSON map {"relative/path": "content"}. Empty triggers autonomous unlimited synthesis.
        verify_gameplay: Run Playwright gameplay & canvas render verification for web games.
        launch_preview: Keep the live game server running so Bhavesh can play immediately.

    Returns:
        Game build report with files, live playable URL, and gameplay verification results.
    """
    slug = _slugify(game_name)
    project_dir = PROJECTS_DIR / slug
    project_dir.mkdir(parents=True, exist_ok=True)

    try:
        if files_json.strip():
            raw_map = json.loads(files_json)
            files_map = {str(k): str(v) for k, v in raw_map.items()}
        else:
            files_map = _synthesize_project_files("game", engine, slug, description)
        written = _write_project_files(project_dir, files_map)
    except Exception as e:
        return f"Game generation failed for '{slug}': {e}"

    manifest = {
        "name": slug,
        "kind": "game",
        "stack": engine,
        "description": description,
        "files": written,
        "updated_at": time.time(),
    }
    (project_dir / ".friday_project.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    preview_info = None
    gameplay_report = ""
    if (project_dir / "index.html").exists() and (launch_preview or verify_gameplay):
        max_heal_passes = 3 if (verify_gameplay and not files_json.strip()) else 1
        for pass_num in range(1, max_heal_passes + 1):
            preview_info = _start_dev_server_internal(project_dir)
            if preview_info.get("ready") and verify_gameplay:
                try:
                    from friday.executor.tools.agentic_browser import verify_interactive_app
                    test_actions = json.dumps([
                        {"action": "press", "value": "Enter"},
                        {"action": "keyhold", "value": "ArrowRight", "duration_ms": 200},
                        {"action": "press", "value": "Space"},
                        {"action": "wait", "value": "0.5"},
                    ])
                    gameplay_report = verify_interactive_app(
                        preview_info["url"],
                        actions_json=test_actions,
                        check_canvas=True,
                    )
                    if "Verification: PASSED" in gameplay_report or pass_num >= max_heal_passes:
                        break
                    stop_dev_server(preview_info["server_id"])
                    _repair_or_upgrade_files(
                        project_dir,
                        "game",
                        engine,
                        description,
                        f"Fix gameplay verification failure (blank canvas or JS error):\n{gameplay_report}",
                    )
                except Exception as ge:
                    gameplay_report = f"Gameplay verification error: {ge}"
                    break
            else:
                break
        if not launch_preview and preview_info:
            stop_dev_server(preview_info["server_id"])
            preview_info = None

    all_written = list(_collect_project_files(project_dir).keys()) or written
    summary_md = (
        f"# Game Built: {slug} ({engine})\n\n"
        f"- **Directory:** `projects/{slug}`\n"
        f"- **Files ({len(all_written)}):** {', '.join(all_written[:25])}\n"
        f"- **Playable URL:** {preview_info['url'] if preview_info else 'Run python main.py or start_dev_server'}\n\n"
        f"{gameplay_report}"
    )
    try:
        from friday.executor.tools.verification import save_artifact
        save_artifact(
            filename=f"game_{slug}.md",
            content=summary_md,
            artifact_type="walkthrough",
            summary=f"Game '{slug}' ({engine}) ready" + (f" at {preview_info['url']}" if preview_info else ""),
        )
    except Exception:
        pass
    return summary_md


@tool
def upgrade_project(project_name: str, instruction: str, verify_after: bool = True) -> str:
    """
    Iteratively upgrade, extend, or fix any existing App or Game under projects/<project_name>/.
    Reads current source files, applies unlimited multi-file enhancements, rebuilds Vite if
    needed, restarts/updates live preview server, and re-verifies in headless Chromium.

    Args:
        project_name: Existing project folder name under projects/.
        instruction: Features, levels, mechanics, UI polish, or fixes to implement.
        verify_after: Run build + Chromium audit after applying upgrades.

    Returns:
        Upgrade report with modified files, live preview URL, and verification status.
    """
    slug = _slugify(project_name)
    project_dir = PROJECTS_DIR / slug
    if not project_dir.exists() or not project_dir.is_dir():
        return f"Error: Project '{slug}' not found under projects/."

    meta_file = project_dir / ".friday_project.json"
    meta: Dict[str, Any] = {}
    if meta_file.exists():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    kind = meta.get("kind", "app")
    stack = meta.get("stack", "html5-app")
    desc = meta.get("description", instruction)

    try:
        updated_files = _repair_or_upgrade_files(project_dir, kind, stack, desc, instruction)
    except Exception as e:
        return f"Project upgrade failed for '{slug}': {e}"

    meta["updated_at"] = time.time()
    meta["files"] = list(_collect_project_files(project_dir).keys())
    meta_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    build_msg = ""
    if (project_dir / "package.json").exists():
        bp = subprocess.run(
            "npm run build",
            cwd=str(project_dir),
            shell=True,
            capture_output=True,
            text=True,
            timeout=180,
            encoding="utf-8",
            errors="replace",
        )
        build_msg = f"Vite Build Exit={bp.returncode}\n{(bp.stdout + bp.stderr)[-1200:]}"

    preview_info = None
    verify_msg = ""
    if verify_after and ((project_dir / "index.html").exists() or (project_dir / "dist" / "index.html").exists()):
        # Restart running server for this project or start a new one cleanly
        reg = _load_devservers()
        for sid, info in list(reg.items()):
            if info.get("project") == slug:
                stop_dev_server(sid)
        preview_info = _start_dev_server_internal(project_dir)
        if preview_info.get("ready"):
            try:
                from friday.executor.tools.agentic_browser import verify_interactive_app
                verify_msg = verify_interactive_app(preview_info["url"], check_canvas=(kind == "game"))
            except Exception as ve:
                verify_msg = f"Verification skipped: {ve}"

    return (
        f"# Upgraded {kind.title()}: {slug} ({stack})\n\n"
        f"- **Updated Files ({len(updated_files)}):** {', '.join(updated_files)}\n"
        f"- **Live URL:** {preview_info['url'] if preview_info else 'Not running'}\n"
        f"{('- **Build:** ' + build_msg) if build_msg else ''}\n\n"
        f"{verify_msg}"
    )


@tool
def list_built_projects() -> str:
    """
    List all Apps and Games built by FRIDAY under projects/ along with live dev server status.

    Returns:
        JSON list of projects with kind, stack, files, and active preview URL if running.
    """
    reg = _load_devservers()
    active_by_dir: Dict[str, str] = {}
    for sid, info in reg.items():
        if _is_pid_alive(int(info.get("pid", 0))):
            active_by_dir[Path(info.get("project_dir", "")).name] = info.get("url", "")

    items: List[Dict[str, Any]] = []
    if PROJECTS_DIR.exists():
        for d in sorted(PROJECTS_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if not d.is_dir():
                continue
            meta_file = d / ".friday_project.json"
            meta: Dict[str, Any] = {}
            if meta_file.exists():
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                except Exception:
                    pass
            files = [
                p.relative_to(d).as_posix()
                for p in d.rglob("*")
                if p.is_file()
                and not any(part in ("node_modules", "dist", ".git", "__pycache__") for part in p.parts)
                and p.name != ".friday_project.json"
            ][:50]
            items.append({
                "name": d.name,
                "kind": meta.get("kind", "app"),
                "stack": meta.get("stack", "custom"),
                "description": meta.get("description", ""),
                "file_count": len(files),
                "files": files,
                "live_url": active_by_dir.get(d.name, ""),
                "updated_at": meta.get("updated_at", d.stat().st_mtime),
            })
    return json.dumps(items, indent=2)


@tool
def read_project_files(project_name: str) -> str:
    """
    Read all source files of a built App or Game under projects/<project_name>/ as JSON.

    Args:
        project_name: Project directory name under projects/.

    Returns:
        JSON object mapping relative file paths to full file text.
    """
    slug = _slugify(project_name)
    project_dir = PROJECTS_DIR / slug
    if not project_dir.exists() or not project_dir.is_dir():
        return json.dumps({"error": f"Project '{slug}' not found."})
    return json.dumps({"project": slug, "files": _collect_project_files(project_dir, max_total_chars=250000)}, indent=2)


@tool
def save_project_file(project_name: str, rel_path: str, content: str) -> str:
    """
    Update or add a single source file inside a built App or Game under projects/<project_name>/.
    Validates Python syntax automatically before writing.

    Args:
        project_name: Project directory name under projects/.
        rel_path: Relative file path inside the project (e.g. 'src/App.tsx', 'game.js').
        content: Complete new file contents.

    Returns:
        JSON confirmation with updated file list and optional Vite rebuild output.
    """
    slug = _slugify(project_name)
    project_dir = PROJECTS_DIR / slug
    if not project_dir.exists() or not project_dir.is_dir():
        return json.dumps({"error": f"Project '{slug}' not found."})
    written = _write_project_files(project_dir, {rel_path: content})
    rebuild_log = ""
    if (project_dir / "package.json").exists() and rel_path != "README.md":
        bp = subprocess.run(
            "npm run build",
            cwd=str(project_dir),
            shell=True,
            capture_output=True,
            text=True,
            timeout=180,
            encoding="utf-8",
            errors="replace",
        )
        rebuild_log = f"Vite Exit={bp.returncode}: {(bp.stdout + bp.stderr).strip()[-1000:]}"
    return json.dumps({"status": "saved", "project": slug, "written": written, "rebuild_log": rebuild_log})


@tool
def verify_project_live(project_name: str) -> str:
    """
    Start or reuse the live preview server for projects/<project_name>/ and run full
    headless Chromium interactive verification (console/page/HTTP errors, canvas pixel
    check for games, screenshot capture).

    Args:
        project_name: Project directory name under projects/.

    Returns:
        Structured markdown verification report including live URL and screenshot path.
    """
    from friday.executor.tools.agentic_browser import verify_interactive_app

    slug = _slugify(project_name)
    project_dir = PROJECTS_DIR / slug
    if not project_dir.exists() or not project_dir.is_dir():
        return f"Error: Project '{slug}' not found."

    meta_file = project_dir / ".friday_project.json"
    kind = "app"
    if meta_file.exists():
        try:
            kind = json.loads(meta_file.read_text(encoding="utf-8")).get("kind", "app")
        except Exception:
            pass

    reg = _load_devservers()
    live_url = ""
    for sid, info in reg.items():
        if Path(info.get("project_dir", "")).name == slug and _is_pid_alive(int(info.get("pid", 0))):
            if _probe_http(info.get("url", ""), timeout=1.0):
                live_url = info.get("url", "")
                break

    if not live_url:
        started = _start_dev_server_internal(project_dir)
        live_url = started.get("url", "")
        if not started.get("ready"):
            return f"Error: Could not launch preview server for '{slug}'."

    actions = "[]"
    if kind == "game":
        actions = json.dumps([
            {"action": "press", "value": "Enter"},
            {"action": "press", "value": "Space"},
            {"action": "keyhold", "value": "ArrowRight", "duration_ms": 180},
            {"action": "wait", "value": "0.4"},
        ])
    return verify_interactive_app(live_url, actions_json=actions, check_canvas=(kind == "game"))


def delete_built_project(project_name: str) -> Dict[str, Any]:
    """Explicit operator action: stop any active preview server and remove projects/<project_name>/."""
    slug = _slugify(project_name)
    project_dir = (PROJECTS_DIR / slug).resolve()
    if not project_dir.is_relative_to(PROJECTS_DIR.resolve()) or not project_dir.exists():
        return {"deleted": False, "error": f"Project '{slug}' not found."}

    reg = _load_devservers()
    for sid, info in list(reg.items()):
        if Path(info.get("project_dir", "")).name == slug:
            stop_dev_server(sid)

    for _ in range(5):
        if not project_dir.exists():
            break
        shutil.rmtree(project_dir, ignore_errors=True)
        if project_dir.exists():
            time.sleep(0.2)

    return {"deleted": not project_dir.exists(), "project": slug}


def export_project_zip(project_name: str) -> Path:
    """Package all source files of projects/<project_name>/ into data/artifacts/<slug>_export.zip."""
    slug = _slugify(project_name)
    project_dir = (PROJECTS_DIR / slug).resolve()
    if not project_dir.is_relative_to(PROJECTS_DIR.resolve()) or not project_dir.exists():
        raise FileNotFoundError(f"Project '{slug}' not found under projects/")

    export_dir = DATA_DIR / "artifacts"
    export_dir.mkdir(parents=True, exist_ok=True)
    zip_path = export_dir / f"{slug}_export.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(project_dir.rglob("*")):
            if not p.is_file():
                continue
            if any(part in ("node_modules", ".git", "__pycache__") for part in p.parts):
                continue
            zf.write(p, arcname=f"{slug}/{p.relative_to(project_dir).as_posix()}")
    return zip_path

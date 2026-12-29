"""
FRIDAY Git Intelligence, Verification Suite & Structured Artifacts Engine.

Brings Antigravity-grade verifiable engineering to FRIDAY:
  - Git status, unified diff inspection, and safe patch checkpoints
  - Structured verification runner (pytest, py_compile, TypeScript, custom checks)
  - Persistent Plans, Reviews, Walkthroughs, and Verification Artifacts in data/artifacts/
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

from smolagents import tool

from friday.config import DATA_DIR, PROJECT_ROOT

ARTIFACTS_DIR = DATA_DIR / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
ARTIFACTS_INDEX = ARTIFACTS_DIR / "index.json"

CHECKPOINTS_DIR = DATA_DIR / "checkpoints"
CHECKPOINTS_DIR.mkdir(parents=True, exist_ok=True)


def _load_artifact_index() -> List[Dict[str, Any]]:
    if not ARTIFACTS_INDEX.exists():
        return []
    try:
        data = json.loads(ARTIFACTS_INDEX.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _record_artifact_entry(entry: Dict[str, Any]) -> None:
    items = _load_artifact_index()
    items = [item for item in items if item.get("filename") != entry.get("filename")]
    items.insert(0, entry)
    ARTIFACTS_INDEX.write_text(json.dumps(items[:200], indent=2), encoding="utf-8")


def _run_git(args: List[str], timeout: int = 15) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
    )


@tool
def git_workspace_status(include_diff_stat: bool = True) -> str:
    """
    Inspect current git branch, modified/untracked files, and diff statistics.

    Args:
        include_diff_stat: Include git diff --stat summary when True.

    Returns:
        Formatted git status and diff stat output.
    """
    try:
        branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
        head = _run_git(["log", "-n", "1", "--oneline"]).stdout.strip()
        status = _run_git(["status", "--short"]).stdout.strip()
        parts = [f"Branch: {branch} ({head})", "", "Status:"]
        parts.append(status if status else "(working tree clean)")
        if include_diff_stat:
            stat = _run_git(["diff", "--stat"]).stdout.strip()
            if stat:
                parts.extend(["", "Diff Stat:", stat])
        return "\n".join(parts)
    except Exception as e:
        return f"Error checking git status: {e}"


@tool
def git_diff_inspect(file_path: str = "", context_lines: int = 3) -> str:
    """
    Inspect the exact unified git diff for tracked workspace changes.

    Args:
        file_path: Optional specific file path relative to project root. Empty inspects all changed tracked files.
        context_lines: Number of context lines around each hunk.

    Returns:
        Unified diff text (truncated cleanly if huge).
    """
    try:
        args = ["diff", f"-U{max(0, min(10, int(context_lines)))}"]
        if file_path.strip():
            args.extend(["--", file_path.strip()])
        res = _run_git(args, timeout=20)
        diff = res.stdout
        if not diff.strip():
            return "No tracked modifications in diff."
        if len(diff) > 16000:
            return diff[:16000] + f"\n\n... (truncated; total {len(diff)} chars)"
        return diff
    except Exception as e:
        return f"Error running git diff: {e}"


@tool
def git_checkpoint(label: str = "checkpoint") -> str:
    """
    Create a safe patch snapshot of all current tracked changes under data/checkpoints/
    without altering the working tree or git HEAD.

    Args:
        label: Descriptive label for the checkpoint file.

    Returns:
        Path and summary of the saved checkpoint patch.
    """
    try:
        safe_label = re.sub(r"[^a-zA-Z0-9_.-]+", "_", label).strip("_") or "checkpoint"
        proc = subprocess.run(
            ["git", "diff", "--binary", "HEAD"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            timeout=20,
        )
        patch_bytes = proc.stdout or b""
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_path = CHECKPOINTS_DIR / f"{ts}_{safe_label}.patch"
        out_path.write_bytes(patch_bytes)
        return f"Saved workspace checkpoint ({len(patch_bytes)} bytes) to {out_path.relative_to(PROJECT_ROOT).as_posix()}"
    except Exception as e:
        return f"Error creating git checkpoint: {e}"


@tool
def run_verification_suite(command: str = "", test_path: str = "", timeout: int = 60) -> str:
    """
    Run an automated verification check (pytest, py_compile, TypeScript/Vite check, or custom command),
    capture exact exit code, duration, and output, and record an immutable verification artifact.

    Args:
        command: Explicit shell verification command to execute (e.g. 'pytest tests/ -q').
        test_path: Optional Python file or test directory to run with venv pytest/py_compile if command is empty.
        timeout: Maximum execution time in seconds (default 60).

    Returns:
        Structured verification report with PASS/FAIL status, exit code, duration, and output.
    """
    py_exe = str(PROJECT_ROOT / "venv" / "Scripts" / "python.exe")
    if not Path(py_exe).exists():
        py_exe = sys.executable

    if command.strip():
        cmd_to_run: Any = command.strip()
        use_shell = True
        label = command.strip()[:80]
    elif test_path.strip():
        target = test_path.strip()
        if "test_" in Path(target).name or Path(PROJECT_ROOT / target).is_dir():
            cmd_to_run = [py_exe, "-m", "pytest", target, "-q"]
            label = f"pytest {target}"
        else:
            cmd_to_run = [py_exe, "-m", "py_compile", target]
            label = f"py_compile {target}"
        use_shell = False
    else:
        cmd_to_run = [py_exe, "-m", "pytest", "-q"]
        use_shell = False
        label = "pytest -q"

    start = time.time()
    try:
        proc = subprocess.run(
            cmd_to_run,
            cwd=str(PROJECT_ROOT),
            shell=use_shell,
            capture_output=True,
            text=True,
            timeout=(3600 if int(timeout) <= 0 else max(5, min(3600, int(timeout)))),
            encoding="utf-8",
            errors="replace",
        )
        duration = round(time.time() - start, 2)
        passed = proc.returncode == 0
        status_label = "PASSED" if passed else "FAILED"
        stdout = (proc.stdout or "").strip()
        stderr = (proc.stderr or "").strip()
        report = (
            f"# Verification Report: {status_label}\n\n"
            f"- **Check:** `{label}`\n"
            f"- **Exit Code:** `{proc.returncode}`\n"
            f"- **Duration:** `{duration}s`\n"
            f"- **Timestamp:** `{time.strftime('%Y-%m-%d %H:%M:%S')}`\n\n"
            f"## STDOUT\n```\n{stdout[:6000] if stdout else '(empty)'}\n```\n\n"
            f"## STDERR\n```\n{stderr[:3000] if stderr else '(empty)'}\n```\n"
        )
        fname = f"verify_{int(time.time())}.md"
        (ARTIFACTS_DIR / fname).write_text(report, encoding="utf-8")
        _record_artifact_entry({
            "filename": fname,
            "type": "verification",
            "summary": f"{status_label}: {label} ({duration}s)",
            "status": status_label.lower(),
            "created_at": time.time(),
        })
        return report
    except subprocess.TimeoutExpired:
        return f"Verification TIMED OUT after {timeout}s for '{label}'."
    except Exception as e:
        return f"Verification execution error: {e}"


@tool
def save_artifact(filename: str, content: str, artifact_type: str = "walkthrough", summary: str = "") -> str:
    """
    Save a structured markdown artifact (implementation_plan, walkthrough, review, research)
    into data/artifacts/ so it appears directly in FRIDAY's Cockpit Artifacts drawer.

    Args:
        filename: Artifact filename (e.g. 'implementation_plan.md', 'walkthrough.md').
        content: Markdown content of the artifact.
        artifact_type: Category ('plan', 'walkthrough', 'review', 'verification', 'research').
        summary: Short 1-line summary for the Cockpit UI.

    Returns:
        Confirmation with saved artifact path.
    """
    clean_name = Path(filename).name
    if not clean_name.endswith((".md", ".txt", ".json")):
        clean_name += ".md"
    target = ARTIFACTS_DIR / clean_name
    target.write_text(content, encoding="utf-8")
    _record_artifact_entry({
        "filename": clean_name,
        "type": artifact_type,
        "summary": summary or clean_name,
        "status": "ready",
        "created_at": time.time(),
    })
    return f"Saved {artifact_type} artifact to {target.relative_to(PROJECT_ROOT).as_posix()}"


@tool
def list_artifacts() -> str:
    """
    List all saved FRIDAY engineering artifacts (plans, walkthroughs, verification reports, screenshots).

    Returns:
        Formatted JSON summary of available artifacts.
    """
    entries = _load_artifact_index()
    shots_dir = DATA_DIR / "browser_captures"
    screenshots = []
    if shots_dir.exists():
        for p in sorted(shots_dir.glob("*.png"), key=lambda x: x.stat().st_mtime, reverse=True)[:20]:
            screenshots.append({
                "filename": p.name,
                "type": "screenshot",
                "created_at": p.stat().st_mtime,
            })
    return json.dumps({"artifacts": entries, "screenshots": screenshots}, indent=2)


@tool
def git_restore_checkpoint(checkpoint_filename: str, dry_run: bool = False) -> str:
    """
    Validate or restore a previously saved checkpoint patch from data/checkpoints/.
    Automatically creates a safety snapshot of current uncommitted changes before applying.

    Args:
        checkpoint_filename: Filename inside data/checkpoints/ (e.g. '20261227_150000_snap.patch').
        dry_run: When True, checks whether the patch applies cleanly without modifying working files.

    Returns:
        Confirmation with pre-restore backup path or check output.
    """
    safe_name = Path(checkpoint_filename).name
    target = CHECKPOINTS_DIR / safe_name
    if not target.exists() or not target.is_file():
        return f"Error: Checkpoint '{safe_name}' not found under data/checkpoints/."

    patch_text = target.read_text(encoding="utf-8", errors="replace")
    if not patch_text.strip():
        return f"Checkpoint '{safe_name}' is empty (working tree was clean at snapshot time)."

    try:
        chk = _run_git(["apply", "--check", str(target)], timeout=20)
        if dry_run:
            return (
                f"Dry-run check for '{safe_name}': CLEAN APPLY READY."
                if chk.returncode == 0
                else f"Dry-run conflict for '{safe_name}':\n{chk.stderr or chk.stdout}"
            )
        # Save safety backup before applying checkpoint
        safety_msg = git_checkpoint(label=f"pre_restore_{target.stem[:20]}")
        if chk.returncode != 0:
            return f"Checkpoint '{safe_name}' does not apply cleanly ({chk.stderr.strip()}). No changes made."
        res = _run_git(["apply", str(target)], timeout=20)
        if res.returncode != 0:
            return f"Failed to apply checkpoint '{safe_name}': {res.stderr or res.stdout}"
        return f"Restored checkpoint '{safe_name}'. Safety backup: {safety_msg}"
    except Exception as e:
        return f"Error restoring checkpoint '{safe_name}': {e}"


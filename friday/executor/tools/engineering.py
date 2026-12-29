"""
FRIDAY Workspace Engineering & Precision Editing Tools.

Provides surgical Antigravity-grade code navigation, AST symbol extraction,
fast regex codebase search, line-range reading, and atomic multi-hunk editing
with automatic backups, unified diff output, and Python syntax validation.
"""

from __future__ import annotations

import ast
import difflib
import fnmatch
import json
import os
import re
import time
from pathlib import Path
from typing import Any, List

from smolagents import tool

from friday.config import DATA_DIR, PROJECT_ROOT
from friday.executor.tools.filesystem import _is_safe_path

_SKIP_DIRS = {
    "venv",
    ".venv",
    "env",
    "node_modules",
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "decompiled_apps",
    "apks",
}

def _should_skip_dir(cur_root: str, d: str) -> bool:
    if d in _SKIP_DIRS:
        return True
    # Skip top-level binary tools/ folder, but NEVER friday/executor/tools/
    return d == "tools" and Path(cur_root).resolve() == PROJECT_ROOT.resolve()

_BACKUPS_DIR = DATA_DIR / "edit_backups"
_BACKUPS_DIR.mkdir(parents=True, exist_ok=True)


def _resolve_workspace_path(file_path: str) -> Path:
    p = Path(file_path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    return p.resolve()


@tool
def grep_search(
    pattern: str,
    directory: str = ".",
    file_glob: str = "*",
    regex: bool = True,
    case_sensitive: bool = False,
    context_lines: int = 1,
    max_results: int = 60,
) -> str:
    """
    Search file contents across the workspace with line numbers and optional context.
    Automatically skips virtualenvs, node_modules, .git, and large binary folders.

    Args:
        pattern: Text or regular expression to search for.
        directory: Directory relative to project root or absolute path inside root.
        file_glob: Filename glob filter such as '*.py', '*.tsx', or '*'.
        regex: Treat pattern as a regular expression when True, or literal substring when False.
        case_sensitive: Enable case-sensitive matching when True.
        context_lines: Number of lines before and after each match (0-3).
        max_results: Maximum matching lines to return (capped at 150).

    Returns:
        Formatted search hits as relative_path:line_number: line_text.
    """
    root = _resolve_workspace_path(directory)
    if not _is_safe_path(root) or not root.exists():
        return f"Error: Invalid or unauthorized search directory: {directory}"

    flags = 0 if case_sensitive else re.IGNORECASE
    try:
        compiled = re.compile(pattern if regex else re.escape(pattern), flags)
    except re.error as e:
        return f"Error: Invalid regex pattern '{pattern}': {e}"

    ctx = max(0, min(3, int(context_lines)))
    cap = max(1, min(150, int(max_results)))
    hits: List[str] = []
    match_count = 0

    for cur_root, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not _should_skip_dir(cur_root, d))
        for fname in sorted(files):
            if not fnmatch.fnmatch(fname, file_glob):
                continue
            fpath = Path(cur_root) / fname
            try:
                if fpath.stat().st_size > 1_500_000:
                    continue
                raw = fpath.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue

            lines = raw.splitlines()
            rel = fpath.relative_to(PROJECT_ROOT).as_posix()
            for idx, line in enumerate(lines):
                if compiled.search(line):
                    match_count += 1
                    start = max(0, idx - ctx)
                    end = min(len(lines), idx + ctx + 1)
                    if ctx > 0:
                        hits.append(f"--- {rel}:{idx + 1} ---")
                        for k in range(start, end):
                            marker = ">" if k == idx else " "
                            hits.append(f"{marker} {k + 1}: {lines[k][:240]}")
                    else:
                        hits.append(f"{rel}:{idx + 1}: {line[:240]}")
                    if match_count >= cap:
                        hits.append(f"... (truncated at {cap} matches)")
                        return "\n".join(hits)

    if not hits:
        return f"No matches for '{pattern}' in {root.relative_to(PROJECT_ROOT) if root != PROJECT_ROOT else '.'}"
    return f"Found {match_count} match(es):\n" + "\n".join(hits)


@tool
def read_file_lines(file_path: str, start_line: int = 1, end_line: int = 200) -> str:
    """
    Read a specific line range of a file with line numbers for surgical code inspection.

    Args:
        file_path: Path to the file (relative to project root or absolute inside project root).
        start_line: 1-based inclusive start line number.
        end_line: 1-based inclusive end line number (max 400 lines per read).

    Returns:
        Line-numbered file excerpt with total line count header.
    """
    path = _resolve_workspace_path(file_path)
    if not _is_safe_path(path):
        return f"Error: Access denied outside project root: {PROJECT_ROOT}"
    if not path.exists() or not path.is_file():
        return f"Error: File not found: {file_path}"

    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception as e:
        return f"Error reading {file_path}: {e}"

    total = len(lines)
    s = max(1, int(start_line))
    e = min(total, max(s, min(int(end_line), s + 399)))
    if total == 0:
        return f"{path.relative_to(PROJECT_ROOT).as_posix()} (empty file)"

    rel = path.relative_to(PROJECT_ROOT).as_posix()
    numbered = [f"{i}: {lines[i - 1]}" for i in range(s, e + 1)]
    return f"File: {rel} (showing lines {s}-{e} of {total})\n" + "\n".join(numbered)


@tool
def extract_code_outline(file_path: str) -> str:
    """
    Extract classes, functions, methods, and line ranges from a source file using AST (Python)
    or structural symbol matching (JS/TS/TSX/CSS).

    Args:
        file_path: Path to the source file inside the workspace.

    Returns:
        Structured symbol outline with line numbers.
    """
    path = _resolve_workspace_path(file_path)
    if not _is_safe_path(path):
        return f"Error: Access denied outside project root: {PROJECT_ROOT}"
    if not path.exists() or not path.is_file():
        return f"Error: File not found: {file_path}"

    text = path.read_text(encoding="utf-8", errors="replace")
    rel = path.relative_to(PROJECT_ROOT).as_posix()

    if path.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError as e:
            return f"SyntaxError in {rel} at line {e.lineno}: {e.msg}"

        items: List[str] = []
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                end_ln = getattr(node, "end_lineno", node.lineno)
                items.append(f"class {node.name} (L{node.lineno}-L{end_ln})")
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        sub_end = getattr(sub, "end_lineno", sub.lineno)
                        prefix = "async def" if isinstance(sub, ast.AsyncFunctionDef) else "def"
                        args = [a.arg for a in sub.args.args]
                        items.append(f"  {prefix} {sub.name}({', '.join(args)}) (L{sub.lineno}-L{sub_end})")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                end_ln = getattr(node, "end_lineno", node.lineno)
                prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
                args = [a.arg for a in node.args.args]
                items.append(f"{prefix} {node.name}({', '.join(args)}) (L{node.lineno}-L{end_ln})")
        return f"Python Outline for {rel} ({len(text.splitlines())} lines):\n" + ("\n".join(items) if items else "(no top-level classes/functions)")

    # Structural fallback for TypeScript / JavaScript / TSX
    lines = text.splitlines()
    sym_re = re.compile(
        r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
        r"(?:function\s+(\w+)|class\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s+)?\(|interface\s+(\w+)|type\s+(\w+)\s*=)"
    )
    items = []
    for idx, line in enumerate(lines, 1):
        m = sym_re.match(line)
        if m:
            sym = next((g for g in m.groups() if g), "")
            items.append(f"L{idx}: {line.strip()[:120]} [{sym}]")
    return f"Symbol Outline for {rel} ({len(lines)} lines):\n" + ("\n".join(items) if items else "(no symbols detected)")


@tool
def multi_edit_file(file_path: str, edits_json: str) -> str:
    """
    Atomically apply one or more exact Target -> Replacement edits to a file.
    Validates ALL targets before modifying disk, creates a timestamped backup,
    validates Python AST syntax for .py files, and returns a unified diff preview.

    Args:
        file_path: Target file path inside the workspace.
        edits_json: JSON list of {"target": "exact old code", "replacement": "new code"} objects.

    Returns:
        Unified diff of applied changes or clear error if any target failed to match.
    """
    path = _resolve_workspace_path(file_path)
    if not _is_safe_path(path):
        return f"Error: Access denied outside project root: {PROJECT_ROOT}"
    if not path.exists() or not path.is_file():
        return f"Error: File not found: {file_path}"

    try:
        edits = json.loads(edits_json)
        if not isinstance(edits, list) or not edits:
            return "Error: edits_json must be a non-empty JSON array of {target, replacement} objects."
    except Exception as e:
        return f"Error parsing edits_json: {e}"

    original = path.read_text(encoding="utf-8", errors="replace")
    updated = original

    # Pre-validate all targets before applying
    for i, edit in enumerate(edits):
        if not isinstance(edit, dict) or "target" not in edit or "replacement" not in edit:
            return f"Error: Edit #{i + 1} must contain 'target' and 'replacement' keys."
        target = edit["target"]
        if not target:
            return f"Error: Edit #{i + 1} has empty target."
        count = updated.count(target)
        if count == 0:
            return f"Error: Edit #{i + 1} target text not found in {file_path}. No changes applied."
        if count > 1:
            return f"Error: Edit #{i + 1} target matched {count} times; provide more surrounding lines for uniqueness."
        updated = updated.replace(target, edit["replacement"], 1)

    if path.suffix == ".py":
        try:
            ast.parse(updated)
        except SyntaxError as e:
            return f"Error: Resulting Python file has SyntaxError at line {e.lineno}: {e.msg}. No changes applied."

    if updated == original:
        return f"No effective changes for {file_path}."

    # Backup before atomic write
    rel_safe = path.relative_to(PROJECT_ROOT).as_posix().replace("/", "__")
    backup_path = _BACKUPS_DIR / f"{rel_safe}.{int(time.time())}.bak"
    backup_path.write_text(original, encoding="utf-8")

    path.write_text(updated, encoding="utf-8")

    diff_lines = list(
        difflib.unified_diff(
            original.splitlines(),
            updated.splitlines(),
            fromfile=f"a/{path.relative_to(PROJECT_ROOT).as_posix()}",
            tofile=f"b/{path.relative_to(PROJECT_ROOT).as_posix()}",
            lineterm="",
        )
    )
    diff_preview = "\n".join(diff_lines[:120])
    if len(diff_lines) > 120:
        diff_preview += f"\n... ({len(diff_lines) - 120} more diff lines)"

    return (
        f"Applied {len(edits)} atomic edit(s) to {path.relative_to(PROJECT_ROOT).as_posix()} "
        f"(backup: {backup_path.name}).\n\n{diff_preview}"
    )


@tool
def find_symbol_references(symbol_name: str, directory: str = ".", file_glob: str = "*.py") -> str:
    """
    Find every definition and usage site of a symbol (class, function, variable, or component)
    across the workspace using whole-word matching, excluding venv/node_modules/.git.

    Args:
        symbol_name: Exact identifier name (e.g. 'generate_unlimited', 'WorldModelTile').
        directory: Subdirectory relative to project root (default '.').
        file_glob: File filter pattern (e.g. '*.py', '*.tsx', '*.ts*').

    Returns:
        Structured summary distinguishing definitions from references with file:line locations.
    """
    root = _resolve_workspace_path(directory)
    if not _is_safe_path(root) or not root.exists():
        return f"Error: Invalid directory: {directory}"
    ident = symbol_name.strip()
    if not ident:
        return "Error: symbol_name required."

    word_re = re.compile(rf"\b{re.escape(ident)}\b")
    def_re = re.compile(rf"^\s*(?:async\s+def|def|class|export\s+(?:const|function|class|interface|type)|const|function|class)\s+{re.escape(ident)}\b")
    defs: List[str] = []
    refs: List[str] = []

    for cur_root, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not _should_skip_dir(cur_root, d))
        for fname in sorted(files):
            if not fnmatch.fnmatch(fname, file_glob):
                continue
            fpath = Path(cur_root) / fname
            try:
                if fpath.stat().st_size > 1_000_000:
                    continue
                lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
            except Exception:
                continue
            rel = fpath.relative_to(PROJECT_ROOT).as_posix()
            for idx, line in enumerate(lines, 1):
                if not word_re.search(line):
                    continue
                entry = f"{rel}:{idx}: {line.strip()[:200]}"
                if def_re.match(line):
                    defs.append(entry)
                elif len(refs) < 100:
                    refs.append(entry)

    out = [f"Symbol '{ident}' — {len(defs)} definition(s), {len(refs)} reference(s):"]
    if defs:
        out.append("\nDefinitions:")
        out.extend(f"  {d}" for d in defs[:30])
    if refs:
        out.append("\nReferences:")
        out.extend(f"  {r}" for r in refs[:80])
    return "\n".join(out)


@tool
def run_diagnostics(target_path: str = "friday") -> str:
    """
    Run static diagnostics across Python and/or TypeScript files:
    checks Python AST compilation on .py files and runs `tsc --noEmit` when checking frontend/.

    Args:
        target_path: File or folder relative to project root (e.g. 'friday/executor', 'frontend').

    Returns:
        Structured diagnostics report with issue counts and exact file:line errors.
    """
    import subprocess
    import sys

    path = _resolve_workspace_path(target_path)
    if not _is_safe_path(path) or not path.exists():
        return f"Error: Invalid or unauthorized path: {target_path}"

    py_errors: List[str] = []
    py_checked = 0
    ts_output = ""

    if path.is_file() and path.suffix == ".py":
        py_files = [path]
    elif path.is_dir():
        py_files = []
        for cur_root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if not _should_skip_dir(cur_root, d)]
            for fn in files:
                if fn.endswith(".py"):
                    py_files.append(Path(cur_root) / fn)
    else:
        py_files = []

    for pf in py_files[:600]:
        py_checked += 1
        try:
            src = pf.read_text(encoding="utf-8", errors="replace")
            ast.parse(src, filename=str(pf))
        except SyntaxError as exc:
            rel = pf.relative_to(PROJECT_ROOT).as_posix()
            py_errors.append(f"{rel}:{exc.lineno}: {exc.msg}")

    if "frontend" in path.parts and (PROJECT_ROOT / "frontend" / "tsconfig.json").exists():
        tsc_bin = PROJECT_ROOT / "frontend" / "node_modules" / ".bin" / ("tsc.cmd" if sys.platform == "win32" else "tsc")
        cmd = [str(tsc_bin), "--noEmit"] if tsc_bin.exists() else ["npx", "tsc", "--noEmit"]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(PROJECT_ROOT / "frontend"),
                capture_output=True,
                text=True,
                timeout=45,
                encoding="utf-8",
                errors="replace",
            )
            ts_output = (proc.stdout + "\n" + proc.stderr).strip() or f"TypeScript check exited {proc.returncode}"
        except Exception as exc:
            ts_output = f"TypeScript diagnostic error: {exc}"

    report = [
        f"# FRIDAY Static Diagnostics: `{path.relative_to(PROJECT_ROOT).as_posix() if path != PROJECT_ROOT else '.'}`",
        f"- **Python files AST-checked:** {py_checked}",
        f"- **Python syntax errors:** {len(py_errors)}",
    ]
    if py_errors:
        report.extend(f"  - {e}" for e in py_errors[:30])
    if ts_output:
        report.append(f"\n## TypeScript Diagnostics\n```\n{ts_output[:3000]}\n```")
    return "\n".join(report)


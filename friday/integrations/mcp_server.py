"""
FRIDAY Bidirectional MCP Server (JSON-RPC 2.0 over stdio or HTTP POST /mcp).

Allows external MCP clients (Antigravity, Claude Desktop, Cursor, VS Code) to
discover and execute all FRIDAY engineering, App/Game Studio, Swarm, Browser,
and Unlimited Execution tools over standard Model Context Protocol.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from friday.config import PROJECT_ROOT
from friday.utils.logger import get_logger

log = get_logger("mcp_server")


def _tool_descriptor(t: Any) -> Dict[str, Any]:
    name = getattr(t, "name", str(t))
    desc = getattr(t, "description", "") or ""
    raw_inputs = getattr(t, "inputs", None) or {}
    props: Dict[str, Any] = {}
    required: List[str] = []
    if isinstance(raw_inputs, dict):
        for k, meta in raw_inputs.items():
            if isinstance(meta, dict):
                t_type = str(meta.get("type", "string")).lower()
                json_type = (
                    "integer"
                    if "int" in t_type
                    else ("number" if "float" in t_type else ("boolean" if "bool" in t_type else "string"))
                )
                props[k] = {
                    "type": json_type,
                    "description": str(meta.get("description", "")),
                }
                if not meta.get("nullable", False) and "default" not in meta:
                    required.append(k)
    return {
        "name": name,
        "description": desc[:1000],
        "inputSchema": {
            "type": "object",
            "properties": props,
            "required": required,
        },
    }


def _list_friday_resources() -> List[Dict[str, Any]]:
    from friday.executor.tools.app_builder import PROJECTS_DIR
    from friday.executor.tools.verification import _load_artifact_index

    resources: List[Dict[str, Any]] = []
    for art in _load_artifact_index()[:30]:
        fname = art.get("filename", "")
        if fname:
            resources.append({
                "uri": f"friday://artifacts/{fname}",
                "name": fname,
                "description": art.get("summary", "FRIDAY engineering artifact"),
                "mimeType": "text/markdown",
            })
    if PROJECTS_DIR.exists():
        for p in sorted(PROJECTS_DIR.iterdir()):
            if p.is_dir() and not p.name.startswith("."):
                resources.append({
                    "uri": f"friday://projects/{p.name}",
                    "name": p.name,
                    "description": f"FRIDAY Studio project folder under projects/{p.name}",
                    "mimeType": "application/json",
                })
    return resources


def _read_friday_resource(uri: str) -> Dict[str, Any]:
    from friday.executor.tools.app_builder import PROJECTS_DIR
    from friday.executor.tools.verification import ARTIFACTS_DIR

    if uri.startswith("friday://artifacts/"):
        fname = Path(uri.split("friday://artifacts/", 1)[1]).name
        target = ARTIFACTS_DIR / fname
        if not target.exists():
            raise FileNotFoundError(f"Artifact not found: {fname}")
        return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": target.read_text(encoding="utf-8", errors="replace")}]}
    if uri.startswith("friday://projects/"):
        pname = Path(uri.split("friday://projects/", 1)[1]).name
        pdir = PROJECTS_DIR / pname
        if not pdir.exists():
            raise FileNotFoundError(f"Project not found: {pname}")
        files = [f.relative_to(pdir).as_posix() for f in sorted(pdir.rglob("*")) if f.is_file() and "node_modules" not in f.parts]
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps({"project": pname, "files": files}, indent=2)}]}
    raise ValueError(f"Unsupported resource URI: {uri}")


def _list_friday_prompts() -> List[Dict[str, Any]]:
    from friday.executor.tools.skills_workflows import list_skills

    prompts: List[Dict[str, Any]] = [
        {
            "name": "unlimited_app_build",
            "description": "Synthesize, verify in headless Chromium, and launch a full-stack React/HTML5 app under projects/.",
            "arguments": [{"name": "spec", "description": "Application specification", "required": True}],
        },
        {
            "name": "unlimited_game_build",
            "description": "Create a 60FPS playable Canvas/Three.js game with Web Audio and Chromium visual QA.",
            "arguments": [{"name": "concept", "description": "Game design & mechanics", "required": True}],
        },
        {
            "name": "parallel_swarm_audit",
            "description": "Fan out isolated swarm agents across backend, frontend, and tests and synthesize findings.",
            "arguments": [{"name": "scope", "description": "Target modules", "required": False}],
        },
    ]
    try:
        for sk in json.loads(list_skills()):
            sname = str(sk.get("name", "")).strip()
            if sname:
                prompts.append({
                    "name": f"skill_{sname}",
                    "description": str(sk.get("description", "Custom FRIDAY skill")),
                    "arguments": [{"name": "context", "description": "Additional context", "required": False}],
                })
    except Exception:
        pass
    return prompts


def _get_friday_prompt(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    arg_str = ", ".join(f"{k}={v}" for k, v in (arguments or {}).items())
    if name.startswith("skill_"):
        from friday.executor.tools.skills_workflows import SKILLS_DIR

        sname = name[len("skill_"):]
        skill_md = SKILLS_DIR / sname / "SKILL.md"
        if skill_md.exists():
            body = skill_md.read_text(encoding="utf-8", errors="replace")
            return {
                "description": f"FRIDAY skill '{sname}'",
                "messages": [{"role": "user", "content": {"type": "text", "text": f"{body}\n\nArgs: {arg_str}"}}],
            }
    templates = {
        "unlimited_app_build": f"Build, compile, and Chromium-verify a production React/Vite application: {arguments.get('spec', 'Interactive app')}",
        "unlimited_game_build": f"Build a 60FPS interactive HTML5/Three.js game and verify canvas pixels + keyboard controls in Chromium: {arguments.get('concept', 'Arcade action game')}",
        "parallel_swarm_audit": f"Launch parallel isolated subagents via spawn_swarm_batch to audit and verify: {arguments.get('scope', 'friday and tests')}",
    }
    if name not in templates:
        raise ValueError(f"Unknown prompt: {name}")
    return {
        "description": name,
        "messages": [{"role": "user", "content": {"type": "text", "text": templates[name]}}],
    }


def handle_jsonrpc_message(msg: Dict[str, Any]) -> Dict[str, Any] | None:
    """Process one MCP JSON-RPC 2.0 request/notification dict and return response dict (or None for notifications)."""
    rid = msg.get("id")
    method = str(msg.get("method", ""))
    params = msg.get("params") or {}

    if method == "notifications/initialized" and rid is None:
        return None

    try:
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                    "serverInfo": {"name": "friday-mcp-server", "version": "2.0.0"},
                },
            }

        if method == "tools/list":
            from friday.executor.agent import _get_tools

            tools = [_tool_descriptor(t) for t in _get_tools()]
            return {"jsonrpc": "2.0", "id": rid, "result": {"tools": tools}}

        if method == "tools/call":
            from friday.executor.agent import _get_tools

            tname = str(params.get("name", ""))
            args = params.get("arguments") or {}
            tool_map = {getattr(t, "name", str(t)): t for t in _get_tools()}
            tool_obj = tool_map.get(tname)
            if tool_obj is None:
                return {
                    "jsonrpc": "2.0",
                    "id": rid,
                    "error": {"code": -32601, "message": f"Unknown tool: {tname}"},
                }
            res = tool_obj(**args)
            text = res if isinstance(res, str) else json.dumps(res, indent=2, default=str)
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"content": [{"type": "text", "text": text}], "isError": False},
            }

        if method == "resources/list":
            return {"jsonrpc": "2.0", "id": rid, "result": {"resources": _list_friday_resources()}}

        if method == "resources/read":
            uri = str(params.get("uri", ""))
            return {"jsonrpc": "2.0", "id": rid, "result": _read_friday_resource(uri)}

        if method == "prompts/list":
            return {"jsonrpc": "2.0", "id": rid, "result": {"prompts": _list_friday_prompts()}}

        if method == "prompts/get":
            pname = str(params.get("name", ""))
            pargs = params.get("arguments") or {}
            return {"jsonrpc": "2.0", "id": rid, "result": _get_friday_prompt(pname, pargs)}

        if rid is None:
            return None
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    except Exception as exc:
        if rid is None:
            return None
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32603, "message": f"{type(exc).__name__}: {exc}"}}


def serve_stdio() -> int:
    """Run FRIDAY as a blocking MCP JSON-RPC 2.0 server on stdin/stdout."""
    log.info(f"FRIDAY MCP Server listening on stdio (workspace={PROJECT_ROOT})")
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_jsonrpc_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0

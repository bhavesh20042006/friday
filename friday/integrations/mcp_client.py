"""
FRIDAY MCP Client — Production Model Context Protocol Runtime (JSON-RPC 2.0 over stdio).

Supports:
  - Loading MCP servers from data/mcp_servers.json and .friday/mcp_config.json
  - Spawning persistent stdio MCP servers with JSON-RPC 2.0 handshake (initialize / tools/list / tools/call / resources/list / resources/read)
  - Exposing FRIDAY's own tools as MCP schemas
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Optional

from friday.config import DATA_DIR, PROJECT_ROOT
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("mcp")

_PROJECT_MCP_CONFIG = PROJECT_ROOT / ".friday" / "mcp_config.json"


@dataclass
class MCPServerConfig:
    """Configuration for an external stdio MCP server."""
    name: str
    command: str
    args: list[str]
    env: dict[str, str] | None = None
    enabled: bool = True


class _StdioMCPConnection:
    """Manages a live JSON-RPC 2.0 stdio connection to a spawned MCP server subprocess."""

    def __init__(self, cfg: MCPServerConfig):
        self.cfg = cfg
        self._proc: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self._req_id = 0
        self._initialized = False

    def is_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self, timeout: float = 10.0) -> None:
        if self.is_alive() and self._initialized:
            return
        self.close()

        env = os.environ.copy()
        if self.cfg.env:
            env.update({str(k): str(v) for k, v in self.cfg.env.items()})

        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        self._proc = subprocess.Popen(
            [self.cfg.command, *(self.cfg.args or [])],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(PROJECT_ROOT),
            env=env,
            creationflags=creation_flags,
        )
        self._initialized = False
        try:
            self._rpc(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}, "resources": {}},
                    "clientInfo": {"name": "FRIDAY", "version": "0.2.0"},
                },
                timeout=timeout,
            )
            self._notify("notifications/initialized", {})
            self._initialized = True
        except Exception:
            self.close()
            raise

    def _write_message(self, payload: dict[str, Any]) -> None:
        if not self._proc or not self._proc.stdin:
            raise RuntimeError(f"MCP server '{self.cfg.name}' stdin closed")
        line = json.dumps(payload, ensure_ascii=False) + "\n"
        self._proc.stdin.write(line.encode("utf-8"))
        self._proc.stdin.flush()

    def _read_message(self, timeout: float = 15.0) -> dict[str, Any]:
        if not self._proc or not self._proc.stdout:
            raise RuntimeError(f"MCP server '{self.cfg.name}' stdout closed")

        result_box: dict[str, Any] = {}
        err_box: dict[str, Exception] = {}

        def _reader() -> None:
            stdout = self._proc.stdout
            assert stdout is not None
            try:
                while True:
                    raw_line = stdout.readline()
                    if not raw_line:
                        err_box["err"] = EOFError(f"MCP server '{self.cfg.name}' closed stdout")
                        return
                    text = raw_line.decode("utf-8", errors="replace").strip()
                    if not text:
                        continue
                    # Support Content-Length framed LSP/MCP stdio as well as line-delimited JSON-RPC
                    if text.lower().startswith("content-length:"):
                        length = int(text.split(":", 1)[1].strip())
                        while True:
                            hdr = stdout.readline()
                            if not hdr or hdr.strip() == b"":
                                break
                        body = stdout.read(length).decode("utf-8", errors="replace")
                        result_box["msg"] = json.loads(body)
                        return
                    try:
                        parsed = json.loads(text)
                        if isinstance(parsed, dict):
                            result_box["msg"] = parsed
                            return
                    except json.JSONDecodeError:
                        # Ignore stray banner lines on stdout
                        continue
            except Exception as exc:
                err_box["err"] = exc

        t = threading.Thread(target=_reader, daemon=True)
        t.start()
        t.join(timeout=timeout)
        if t.is_alive():
            raise TimeoutError(f"MCP server '{self.cfg.name}' timed out waiting for JSON-RPC response ({timeout}s)")
        if "err" in err_box:
            raise err_box["err"]
        return result_box["msg"]

    def _notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        msg: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self._write_message(msg)

    def _rpc(self, method: str, params: dict[str, Any] | None = None, timeout: float = 20.0) -> Any:
        with self._lock:
            self._req_id += 1
            req_id = self._req_id
            payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
            if params is not None:
                payload["params"] = params
            self._write_message(payload)

            deadline = time.time() + timeout
            while True:
                remaining = max(0.5, deadline - time.time())
                msg = self._read_message(timeout=remaining)
                # Skip async notifications without matching id
                if msg.get("id") != req_id:
                    if time.time() >= deadline:
                        raise TimeoutError(f"Timed out awaiting response id={req_id} for {method}")
                    continue
                if "error" in msg and msg["error"] is not None:
                    err = msg["error"]
                    raise RuntimeError(f"MCP RPC error ({err.get('code')}): {err.get('message')}")
                return msg.get("result")

    def request(self, method: str, params: dict[str, Any] | None = None, timeout: float = 25.0) -> Any:
        if not self.is_alive() or not self._initialized:
            self.start(timeout=min(15.0, timeout))
        return self._rpc(method, params, timeout=timeout)

    def close(self) -> None:
        proc = self._proc
        self._proc = None
        self._initialized = False
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass


class MCPClient:
    """
    Production client for the Model Context Protocol.
    Spawns stdio MCP servers, caches discovered tools/resources, and executes remote tools.
    """

    def __init__(self):
        self.config_path = DATA_DIR / "mcp_servers.json"
        self.servers: dict[str, MCPServerConfig] = {}
        self._connections: dict[str, _StdioMCPConnection] = {}
        self._tools: dict[str, dict] = {}
        self._resources: dict[str, list[dict[str, Any]]] = {}
        self._load_config()

    def _ingest_config_dict(self, data: dict[str, Any]) -> None:
        # Support both {"servers": {...}} and Antigravity's {"mcpServers": {...}}
        raw_servers = data.get("servers") or data.get("mcpServers") or {}
        if not isinstance(raw_servers, dict):
            return
        for name, cfg in raw_servers.items():
            if not isinstance(cfg, dict):
                continue
            self.servers[name] = MCPServerConfig(
                name=cfg.get("name", name),
                command=cfg.get("command", ""),
                args=list(cfg.get("args", []) or []),
                env=cfg.get("env"),
                enabled=bool(cfg.get("enabled", not cfg.get("disabled", False))),
            )

    def _load_config(self) -> None:
        """Load MCP server configurations from data/ and .friday/."""
        if self.config_path.exists():
            try:
                self._ingest_config_dict(json.loads(self.config_path.read_text(encoding="utf-8")))
            except Exception as e:
                log.warning(f"MCP config load failed: {e}")
        else:
            self._create_default_config()

        if _PROJECT_MCP_CONFIG.exists():
            try:
                self._ingest_config_dict(json.loads(_PROJECT_MCP_CONFIG.read_text(encoding="utf-8")))
            except Exception as e:
                log.warning(f"Project MCP config load failed: {e}")

    def _save_config(self) -> None:
        payload = {"servers": {name: asdict(cfg) for name, cfg in self.servers.items()}}
        self.config_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _create_default_config(self) -> None:
        """Create a default MCP server configuration."""
        default = {
            "servers": {
                "filesystem": {
                    "name": "filesystem",
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-filesystem", str(DATA_DIR)],
                    "enabled": False,
                },
            }
        }
        try:
            self.config_path.write_text(json.dumps(default, indent=2), encoding="utf-8")
        except Exception as e:
            log.warning(f"MCP default config creation failed: {e}")

    def add_server(
        self,
        name: str,
        command: str,
        args: list[str] | None = None,
        env: dict[str, str] | None = None,
        enabled: bool = True,
    ) -> MCPServerConfig:
        """Register or update an external MCP server and persist to disk."""
        cfg = MCPServerConfig(
            name=name.strip(),
            command=command.strip(),
            args=list(args or []),
            env=env,
            enabled=bool(enabled),
        )
        if name in self._connections:
            self._connections.pop(name).close()
        self.servers[cfg.name] = cfg
        self._save_config()
        event_bus.emit("mcp_server_added", {"server": cfg.name, "command": cfg.command, "enabled": cfg.enabled})
        return cfg

    def remove_server(self, name: str) -> bool:
        if name not in self.servers:
            return False
        if name in self._connections:
            self._connections.pop(name).close()
        self.servers.pop(name, None)
        for key in [k for k in list(self._tools) if k.startswith(f"{name}:")]:
            self._tools.pop(key, None)
        self._resources.pop(name, None)
        self._save_config()
        return True

    def _get_conn(self, server_name: str) -> _StdioMCPConnection:
        cfg = self.servers.get(server_name)
        if not cfg:
            raise KeyError(f"MCP server '{server_name}' is not configured")
        if not cfg.enabled:
            raise RuntimeError(f"MCP server '{server_name}' is disabled")
        conn = self._connections.get(server_name)
        if conn is None:
            conn = _StdioMCPConnection(cfg)
            self._connections[server_name] = conn
        return conn

    def discover_tools(self, server_name: Optional[str] = None) -> list[dict[str, Any]]:
        """Spawn enabled stdio MCP servers, perform JSON-RPC handshake, and return discovered tools."""
        discovered: list[dict[str, Any]] = []
        targets = (
            [self.servers[server_name]]
            if server_name and server_name in self.servers
            else list(self.servers.values())
        )
        for cfg in targets:
            if not cfg.enabled:
                continue
            try:
                conn = self._get_conn(cfg.name)
                res = conn.request("tools/list", {}, timeout=20.0) or {}
                tools_list = res.get("tools", []) if isinstance(res, dict) else []
                for t in tools_list:
                    tname = t.get("name", "")
                    if not tname:
                        continue
                    record = {
                        "server": cfg.name,
                        "name": tname,
                        "description": t.get("description", ""),
                        "inputSchema": t.get("inputSchema", {}),
                        "status": "connected",
                    }
                    self._tools[f"{cfg.name}:{tname}"] = record
                    discovered.append(record)
                event_bus.emit("mcp_tools_discovered", {"server": cfg.name, "count": len(tools_list)})
            except Exception as e:
                log.warning(f"MCP server {cfg.name} tool discovery failed: {e}")
                discovered.append({
                    "server": cfg.name,
                    "status": "error",
                    "error": str(e),
                })
        return discovered

    def call_tool(self, server_name: str, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Invoke a tool on a live MCP server via JSON-RPC tools/call."""
        conn = self._get_conn(server_name)
        event_bus.emit("mcp_tool_call", {"server": server_name, "tool": tool_name})
        res = conn.request(
            "tools/call",
            {"name": tool_name, "arguments": dict(arguments or {})},
            timeout=45.0,
        )
        return {"server": server_name, "tool": tool_name, "result": res}

    def list_resources(self, server_name: Optional[str] = None) -> list[dict[str, Any]]:
        """Discover resources exposed by enabled MCP servers via resources/list."""
        out: list[dict[str, Any]] = []
        targets = (
            [self.servers[server_name]]
            if server_name and server_name in self.servers
            else list(self.servers.values())
        )
        for cfg in targets:
            if not cfg.enabled:
                continue
            try:
                conn = self._get_conn(cfg.name)
                res = conn.request("resources/list", {}, timeout=15.0) or {}
                items = res.get("resources", []) if isinstance(res, dict) else []
                self._resources[cfg.name] = items
                for item in items:
                    out.append({"server": cfg.name, **item})
            except Exception as e:
                log.warning(f"MCP server {cfg.name} resources/list failed: {e}")
        return out

    def read_resource(self, server_name: str, uri: str) -> dict[str, Any]:
        """Read a resource URI from an enabled MCP server via resources/read."""
        conn = self._get_conn(server_name)
        res = conn.request("resources/read", {"uri": uri}, timeout=20.0)
        return {"server": server_name, "uri": uri, "result": res}

    def get_tool(self, server_name: str, tool_name: str) -> dict[str, Any] | None:
        """Get cached metadata for a discovered MCP tool."""
        return self._tools.get(f"{server_name}:{tool_name}")

    def register_local_tools(self) -> list[dict[str, Any]]:
        """
        Expose FRIDAY's own tools as MCP-compatible descriptors.
        """
        from friday.executor.agent import _get_tools

        tools = _get_tools()
        mcp_tools = []
        for tool in tools:
            tool_name = getattr(tool, "name", str(tool))
            tool_desc = getattr(tool, "description", "No description")
            inputs = getattr(tool, "inputs", None) or {}
            mcp_tools.append({
                "name": tool_name,
                "description": tool_desc,
                "inputSchema": {
                    "type": "object",
                    "properties": inputs if isinstance(inputs, dict) else {},
                },
            })
        return mcp_tools

    def get_status(self) -> dict[str, Any]:
        """Get live MCP client status, server states, and cached tools."""
        return {
            "servers_configured": len(self.servers),
            "servers_enabled": sum(1 for s in self.servers.values() if s.enabled),
            "servers_connected": sum(1 for c in self._connections.values() if c.is_alive()),
            "tools_discovered": len(self._tools),
            "tools": list(self._tools.values()),
            "servers": [
                {
                    "name": s.name,
                    "command": s.command,
                    "args": s.args,
                    "enabled": s.enabled,
                    "connected": bool(self._connections.get(s.name) and self._connections[s.name].is_alive()),
                }
                for s in self.servers.values()
            ],
            "local_tools_available": len(self.register_local_tools()),
        }


# ── Singleton ────────────────────────────────────────────────────────────────

_mcp_client: MCPClient | None = None


def get_mcp_client() -> MCPClient:
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient()
        log.info("MCP Client initialized (stdio JSON-RPC 2.0 ready)")
    return _mcp_client

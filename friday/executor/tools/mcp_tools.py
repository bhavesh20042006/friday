"""
FRIDAY SmolAgents MCP Tools — First-class access to external stdio MCP servers & resources.
"""

from __future__ import annotations

import json
from smolagents import tool

from friday.integrations.mcp_client import get_mcp_client


@tool
def mcp_list_servers() -> str:
    """
    List all configured MCP servers, their connection state, and discovered remote tools.

    Returns:
        JSON status report from FRIDAY's MCP runtime.
    """
    return json.dumps(get_mcp_client().get_status(), indent=2)


@tool
def mcp_add_server(name: str, command: str, args_json: str = "[]", enabled: bool = True) -> str:
    """
    Register or update an external stdio MCP server in FRIDAY's persistent MCP registry.

    Args:
        name: Unique server identifier (e.g. 'sqlite', 'github', 'custom_py').
        command: Executable command (e.g. 'python', 'npx', 'uvx').
        args_json: JSON array of CLI arguments passed to the command.
        enabled: Enable immediately for discovery and calls when True.

    Returns:
        Confirmation JSON with registered server configuration.
    """
    try:
        args = json.loads(args_json) if args_json.strip() else []
        if not isinstance(args, list):
            return "Error: args_json must be a JSON array of argument strings."
    except Exception as e:
        return f"Error parsing args_json: {e}"

    cfg = get_mcp_client().add_server(name=name, command=command, args=[str(a) for a in args], enabled=enabled)
    return json.dumps({"status": "registered", "name": cfg.name, "command": cfg.command, "args": cfg.args, "enabled": cfg.enabled}, indent=2)


@tool
def mcp_discover_tools(server_name: str = "") -> str:
    """
    Connect to enabled MCP server(s) via JSON-RPC stdio and list all exposed remote tools.

    Args:
        server_name: Optional specific server name; leave empty to scan every enabled MCP server.

    Returns:
        JSON array of discovered MCP tool descriptors and schemas.
    """
    items = get_mcp_client().discover_tools(server_name=server_name.strip() or None)
    return json.dumps(items, indent=2)


@tool
def mcp_call_tool(server_name: str, tool_name: str, arguments_json: str = "{}") -> str:
    """
    Call a tool exposed by a connected external MCP server.

    Args:
        server_name: Registered enabled MCP server name.
        tool_name: Exact remote MCP tool name from mcp_discover_tools.
        arguments_json: JSON object of arguments matching the tool's inputSchema.

    Returns:
        JSON result returned by the remote MCP server.
    """
    try:
        args = json.loads(arguments_json) if arguments_json.strip() else {}
        if not isinstance(args, dict):
            return "Error: arguments_json must be a JSON object."
    except Exception as e:
        return f"Error parsing arguments_json: {e}"

    try:
        res = get_mcp_client().call_tool(server_name=server_name.strip(), tool_name=tool_name.strip(), arguments=args)
        return json.dumps(res, indent=2)
    except Exception as e:
        return f"MCP tool call failed: {e}"


@tool
def mcp_list_resources(server_name: str = "") -> str:
    """
    List available resources exposed by enabled external MCP servers.

    Args:
        server_name: Optional server filter.

    Returns:
        JSON array of MCP resources.
    """
    items = get_mcp_client().list_resources(server_name=server_name.strip() or None)
    return json.dumps(items, indent=2)


@tool
def mcp_read_resource(server_name: str, uri: str) -> str:
    """
    Read a specific MCP resource URI from an enabled MCP server.

    Args:
        server_name: Registered enabled MCP server name.
        uri: Resource URI returned by mcp_list_resources.

    Returns:
        JSON resource contents.
    """
    try:
        res = get_mcp_client().read_resource(server_name=server_name.strip(), uri=uri.strip())
        return json.dumps(res, indent=2)
    except Exception as e:
        return f"MCP read_resource failed: {e}"

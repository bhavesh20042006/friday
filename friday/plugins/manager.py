"""
FRIDAY Plugin Manager -- Dynamic tool registration.

Allows FRIDAY to expand his capabilities by loading Python tools from the
'plugins' directory at runtime. This enables safe 'self-improvement'
without modifying core source code.
"""

import importlib.util
import os
from pathlib import Path
from smolagents import tool
from friday.utils.logger import get_logger

log = get_logger("system")

PLUGIN_DIR = Path(__file__).resolve().parent

def load_plugins():
    """
    Scans the plugins directory for .py files and extracts functions 
    decorated with @tool.
    """
    tools = []
    
    if not PLUGIN_DIR.exists():
        PLUGIN_DIR.mkdir(parents=True, exist_ok=True)
        return tools

    for file in PLUGIN_DIR.glob("*.py"):
        if file.name == "__init__.py" or file.name == "manager.py":
            continue
            
        try:
            # Dynamic import
            module_name = f"friday.plugins.{file.stem}"
            spec = importlib.util.spec_from_file_location(module_name, file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find all functions decorated with @tool
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                # In smolagents, tools are usually instances of Tool or functions with specific attributes
                if hasattr(attr, "_is_tool") or (hasattr(attr, "name") and hasattr(attr, "description") and callable(attr)):
                    tools.append(attr)
                    log.info(f"Loaded plugin tool: [bold]{attr_name}[/] from {file.name}")
                    
        except Exception as e:
            log.error(f"Failed to load plugin {file.name}: {e}")

    try:
        from friday.plugins.bundles import load_enabled_bundle_tools
        tools.extend(load_enabled_bundle_tools())
    except Exception as be:
        log.warning(f"Failed to load plugin bundle tools: {be}")

    return tools

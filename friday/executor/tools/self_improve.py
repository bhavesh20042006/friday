"""
FRIDAY Auto-Coder / Self-Improvement Module.

Provides FRIDAY with the ability to write, save, and dynamically execute
new Python tools, allowing him to permanently improve his own capabilities.
"""

from __future__ import annotations
import os
import importlib.util
from pathlib import Path
from smolagents import tool
from friday.utils.logger import get_logger

log = get_logger("self_improve")

_AUTO_TOOLS_DIR = Path(__file__).parent / "auto_tools"

def _ensure_auto_tools_dir():
    _AUTO_TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    init_file = _AUTO_TOOLS_DIR / "__init__.py"
    if not init_file.exists():
        init_file.touch()

_ensure_auto_tools_dir()

# Initialize the global AutoUpgradeFramework
from friday.executor.tools.auto_upgrade import AutoUpgradeFramework
upgrade_framework = AutoUpgradeFramework()


@tool
def write_and_install_new_tool(module_name: str, code: str) -> str:
    """
    Self-Improvement Protocol: Write and permanently install a new Python tool into FRIDAY's architecture.
    Use this when you encounter a problem you cannot solve with existing tools, and you need to invent a new capability.
    Use this proactively during your autonomous cycles to refactor yourself or permanently store logic based on recent Lessons Learned.
    
    The code must contain a valid @tool decorated function.

    Args:
        module_name: The name of the python file to create (e.g., 'data_parser' or 'advanced_math'). Do not include '.py'.
        code: The complete, valid Python code for the new tool. Must include 'from smolagents import tool' and the @tool decorator.

    Returns:
        Confirmation that the new tool was compiled and saved permanently.
    """
    try:
        if not module_name.isidentifier():
            return "Error: module_name must be a valid Python identifier (no spaces, special chars)."
            
        upgrade_payload = {
            "module_name": module_name,
            "code": code,
            "description": f"Auto-generated tool {module_name}"
        }
        
        upgrade_framework.add_upgrade(upgrade_payload)
        
        if not upgrade_framework.validate_upgrade(upgrade_payload):
            return "Error: Self-Improvement upgrade failed validation protocols (syntax or security)."
        
        file_path = _AUTO_TOOLS_DIR / f"{module_name}.py"
        
        # Write the new code to disk permanently
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(code)
            
        upgrade_framework.apply_upgrade(upgrade_payload)
            
        # Attempt to load it dynamically to verify it has tools
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # Self-Healing: Generate a quick pytest file to verify it doesn't crash on import
        test_file_path = _AUTO_TOOLS_DIR / f"test_{module_name}.py"
        test_code = f"""
import pytest
from {module_name} import *

def test_module_loads():
    assert True # If we get here, the module imports successfully without side-effect crashes
"""
        with open(test_file_path, "w", encoding="utf-8") as f:
            f.write(test_code)
            
        # Run pytest (requires pytest to be installed, we assume it is or will fail gracefully)
        import subprocess
        result = subprocess.run(["pytest", str(test_file_path)], capture_output=True, text=True)
        if result.returncode != 0:
            os.remove(file_path)
            os.remove(test_file_path)
            return f"Error: Self-Healing mechanism triggered. The tool failed its automated tests and was reverted.\\nTest Output:\\n{result.stdout}"
        
        os.remove(test_file_path) # Clean up test file on success
        
        tools_found = 0
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            # SmolAgents tools have a 'name' and 'description' or are instances of Tool
            if hasattr(attr, "name") and hasattr(attr, "description") and callable(attr):
                tools_found += 1
                
        if tools_found == 0:
            log.warning(f"Self-improvement code saved, but no @tool decorators found in {module_name}.")
            return f"Tool saved to {file_path}, but no @tool decorated functions were detected in it."
            
        log.info(f"Self-Improvement: Successfully wrote and verified new tool module '{module_name}' with {tools_found} tools.")
        return f"Self-Improvement Success! Wrote {module_name}.py containing {tools_found} tools to permanent storage at {file_path}. They will be loaded on the next core cycle."
        
    except Exception as e:
        return f"Self-Improvement failure: {e}"


def get_auto_generated_tools() -> list:
    """Dynamically load and return all auto-generated tools from the auto_tools directory."""
    _ensure_auto_tools_dir()
    tools = []
    
    for filename in os.listdir(_AUTO_TOOLS_DIR):
        if filename.endswith(".py") and not filename.startswith("__") and not filename.startswith("test_"):
            module_name = filename[:-3]
            file_path = _AUTO_TOOLS_DIR / filename
            
            try:
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if hasattr(attr, "name") and hasattr(attr, "description") and callable(attr):
                        # Ensure it's not a generic import but an actual instantiated tool
                        tools.append(attr)
            except Exception as e:
                log.error(f"Failed to load auto-generated tool {module_name}: {e}")
                
    return tools

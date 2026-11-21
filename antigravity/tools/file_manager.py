"""
File Manager Tool for Antigravity.
"""

from __future__ import annotations
import os
import glob
from pathlib import Path
from typing import Any, Dict, List, Optional
from antigravity.tools.base_tool import BaseTool


class FileManagerTool(BaseTool):
    """Provides safe read, write, search, and directory inspection operations."""

    name: str = "file_manager"
    description: str = "Perform filesystem actions: read file, write file, search directory, or list files."

    def execute(self, action: str, path: str, content: str = "") -> Dict[str, Any]:
        """
        Actions:
          - 'read': returns text content
          - 'write': writes content to file
          - 'list': lists directory items
          - 'search': recursively searches for file pattern
        """
        target = Path(path).resolve()

        if action == "read":
            if not target.exists():
                return {"success": False, "error": f"File not found: {target}"}
            try:
                with open(target, "r", encoding="utf-8", errors="replace") as f:
                    data = f.read()
                return {"success": True, "content": data, "size_bytes": len(data)}
            except Exception as e:
                return {"success": False, "error": str(e)}

        elif action == "write":
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                with open(target, "w", encoding="utf-8") as f:
                    f.write(content)
                return {"success": True, "path": str(target), "bytes_written": len(content)}
            except Exception as e:
                return {"success": False, "error": str(e)}

        elif action == "list":
            if not target.exists() or not target.is_dir():
                return {"success": False, "error": f"Directory not found: {target}"}
            try:
                items = os.listdir(target)
                return {"success": True, "items": items, "count": len(items)}
            except Exception as e:
                return {"success": False, "error": str(e)}

        elif action == "search":
            try:
                pattern = str(target)
                matches = glob.glob(pattern, recursive=True)
                return {"success": True, "matches": matches[:50], "total": len(matches)}
            except Exception as e:
                return {"success": False, "error": str(e)}

        return {"success": False, "error": f"Unknown action '{action}'"}

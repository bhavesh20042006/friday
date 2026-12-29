"""
FRIDAY Filesystem Tools — File read/write/search operations for SmolAgents.
Enforces secure sandboxing boundaries to prevent directory traversal exploits.
"""

from __future__ import annotations

import glob
import os
from pathlib import Path
import ast

from smolagents import tool
from friday.config import PROJECT_ROOT


def _is_safe_path(file_path: str | Path) -> bool:
    """Check if the target path is inside the authorized project workspace directory."""
    try:
        resolved_path = Path(file_path).resolve()
        # Path must be within the FRIDAY project root folder
        return resolved_path.is_relative_to(PROJECT_ROOT)
    except Exception:
        return False


@tool
def read_file(file_path: str) -> str:
    """
    Read the contents of a file from the filesystem.

    Args:
        file_path: Absolute or relative path to the file to read.

    Returns:
        The contents of the file as a string.
    """
    path = Path(file_path).resolve()
    if not _is_safe_path(path):
        return f"Error: Access denied. Paths must be inside the project root: {PROJECT_ROOT}"
        
    if not path.exists():
        return f"Error: File not found: {path}"
    if not path.is_file():
        return f"Error: Not a file: {path}"
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        if len(content) > 250000:
            return content[:250000] + f"\n\n... (truncated at 250k, total {len(content)} chars; use read_file_lines for slices)"
        return content
    except Exception as e:
        return f"Error reading file: {e}"


@tool
def write_file(file_path: str, content: str) -> str:
    """
    Write content to a file. Creates the file and parent directories if they don't exist.
    
    CRITICAL RESTRICTION: You are strictly forbidden from deleting files. 
    Do NOT write empty content to a file to delete it.

    Args:
        file_path: Absolute or relative path to the file to write.
        content: The content to write to the file.

    Returns:
        Confirmation message with the file path and size.
    """
    if not content or content.isspace():
        return "Error: You are strictly forbidden from deleting files. Writing empty content is not allowed."
        
    path = Path(file_path).resolve()
    if not _is_safe_path(path):
        return f"Error: Access denied. Target path must be inside the project root: {PROJECT_ROOT}"
        
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Successfully wrote {len(content)} chars to {path}"
    except Exception as e:
        return f"Error writing file: {e}"


@tool
def list_directory(directory_path: str) -> str:
    """
    List all files and subdirectories in a directory.

    Args:
        directory_path: Path to the directory to list.

    Returns:
        Formatted listing of directory contents with file sizes.
    """
    path = Path(directory_path).resolve()
    if not _is_safe_path(path):
        return f"Error: Access denied. Directory must be inside the project root: {PROJECT_ROOT}"
        
    if not path.exists():
        return f"Error: Directory not found: {path}"
    if not path.is_dir():
        return f"Error: Not a directory: {path}"

    entries = []
    try:
        for item in sorted(path.iterdir()):
            if item.is_dir():
                count = sum(1 for _ in item.rglob("*") if _.is_file())
                entries.append(f"📁 {item.name}/ ({count} files)")
            else:
                size = item.stat().st_size
                if size < 1024:
                    size_str = f"{size} B"
                elif size < 1024 * 1024:
                    size_str = f"{size/1024:.1f} KB"
                else:
                    size_str = f"{size/(1024*1024):.1f} MB"
                entries.append(f"📄 {item.name} ({size_str})")
    except PermissionError:
        return f"Error: Permission denied for {path}"

    if not entries:
        return f"Directory is empty: {path}"

    return f"Contents of {path}:\n" + "\n".join(entries)


@tool
def search_files(pattern: str, directory: str = ".") -> str:
    """
    Search for files matching a glob pattern in a directory.

    Args:
        pattern: Glob pattern (e.g., '*.py', '**/*.json').
        directory: Root directory to search in.

    Returns:
        List of matching file paths.
    """
    root = Path(directory).resolve()
    if not _is_safe_path(root):
        return f"Error: Access denied. Directory must be inside the project root: {PROJECT_ROOT}"
        
    try:
        matches = list(root.glob(pattern))[:100]  # Cap at 100 results
        if not matches:
            return f"No files matching '{pattern}' found in {root}"
        result = f"Found {len(matches)} files matching '{pattern}':\n"
        result += "\n".join(str(m) for m in matches)
        return result
    except Exception as e:
        return f"Error searching: {e}"


@tool
def verify_python_syntax(code: str) -> str:
    """
    Tests if a given string is valid Python code by compiling it.
    ALWAYS use this tool to test your code before writing it to a file.
    
    Args:
        code: The Python code to test.
    """
    try:
        ast.parse(code)
        return "Valid syntax. The code compiles successfully."
    except SyntaxError as e:
        return f"Syntax Error: {e.msg} at line {e.lineno}, column {e.offset}"
    except Exception as e:
        return f"Error parsing code: {str(e)}"


@tool
def replace_in_file(filepath: str, target_text: str, replacement_text: str) -> str:
    """
    Replaces a specific substring in a file with new text.
    
    Args:
        filepath: The path to the file.
        target_text: The string to search for.
        replacement_text: The string to replace it with.
    """
    path = Path(filepath).resolve()
    if not _is_safe_path(path):
        return f"Error: Access denied. Target file must be inside the project root: {PROJECT_ROOT}"
        
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if target_text not in content:
            return f"Error: Target text not found in {filepath}."
            
        new_content = content.replace(target_text, replacement_text)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(new_content)
            
        return f"Successfully replaced text in {filepath}"
    except Exception as e:
        return f"Error replacing text in file {filepath}: {str(e)}"


@tool
def rename_path(old_path: str, new_path: str) -> str:
    """
    Renames a file or folder.
    
    Args:
        old_path: The current path.
        new_path: The new destination path.
    """
    old = Path(old_path).resolve()
    new = Path(new_path).resolve()
    
    if not (_is_safe_path(old) and _is_safe_path(new)):
        return f"Error: Access denied. Paths must be inside the project root: {PROJECT_ROOT}"
        
    try:
        if not old.exists():
            return f"Error: Source path '{old_path}' does not exist."
            
        if new.exists():
            return f"Error: Destination path '{new_path}' already exists."
            
        os.rename(old, new)
        return f"Successfully renamed '{old_path}' to '{new_path}'"
    except Exception as e:
        return f"Error renaming path '{old_path}': {str(e)}"

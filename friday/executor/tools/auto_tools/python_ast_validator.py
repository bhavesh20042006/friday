
from smolagents import tool
import ast

@tool
def validate_python_ast(file_path: str) -> str:
    """Validate the Python AST syntax of a given file.

    Args:
        file_path: Path to the Python file to validate.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code_content = f.read()
        ast.parse(code_content)
        return f"SUCCESS: {file_path} is syntactically valid."
    except Exception as e:
        return f"ERROR: AST validation failed for {file_path}: {str(e)}"

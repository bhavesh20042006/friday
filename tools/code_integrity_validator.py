from smolagents import tool
import ast

@tool
def validate_code_integrity(code_content: str) -> str:
    """Validates Python code syntax integrity using Python's built-in ast module.

    Args:
        code_content: The Python source code string to validate.
    """
    try:
        ast.parse(code_content)
        return "SUCCESS: Code syntax is valid and integrity check passed."
    except SyntaxError as e:
        return f"SYNTAX ERROR: Line {e.lineno}, Offset {e.offset}: {e.text} ({e.msg})"
    except Exception as ex:
        return f"ERROR: {str(ex)}"

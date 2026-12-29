from smolagents import tool
import ast

@tool
def ast_linter_validator(code_string: str) -> str:
    """Performs programmatic AST syntax validation and basic structural linting on a Python code string.
    
    Args:
        code_string: The Python source code string to validate and lint.
        
    Returns:
        A formatted status string reporting whether the code is valid AST syntax and listing any basic node statistics or syntax errors.
    """
    try:
        tree = ast.parse(code_string)
    except SyntaxError as e:
        return f"SYNTAX ERROR: Line {e.lineno}, Col {e.offset}: {e.text} - {e.msg}"
    except Exception as e:
        return f"ERROR: {str(e)}"
    
    # Gather basic metrics
    functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    classes = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                imports.append(n.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.append(node.module)
                
    report = (
        f"SUCCESS: AST Syntax Validated Successfully.\n"
        f" - Functions found ({len(functions)}): {functions}\n"
        f" - Classes found ({len(classes)}): {classes}\n"
        f" - Imports found ({len(imports)}): {list(set(imports))}"
    )
    return report

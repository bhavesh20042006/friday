from smolagents import tool
import py_compile
import ast
import os

@tool
def analyze_python_code_integrity(file_path: str) -> str:
    """Automated semantic code analysis and syntax checker for Python files using py_compile and ast.

    Args:
        file_path: Path to the Python file to analyze.
    """
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' does not exist."
    
    # 1. Syntax check via py_compile
    try:
        py_compile.compile(file_path, doraise=True)
    except py_compile.PyCompileError as e:
        return f"Syntax Error: {str(e)}"
    except Exception as e:
        return f"Compilation Error: {str(e)}"
    
    # 2. Semantic/AST check
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source_code = f.read()
        tree = ast.parse(source_code, filename=file_path)
    except SyntaxError as se:
        return f"AST Syntax Error: {str(se)}"
    except Exception as e:
        return f"AST Parse Error: {str(e)}"
    
    # Collect some basic metrics
    classes = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    
    return f"Success: File '{file_path}' passed syntax and AST validation. Found {len(classes)} classes and {len(functions)} functions."

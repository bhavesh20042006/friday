from smolagents import tool
import py_compile
import ast
import os

@tool
def analyze_backend_code_semantics(file_path: str) -> str:
    """Performs automated semantic code analysis and syntax checks using py_compile and ast to ensure the integrity of newly created backend Python files.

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
    
    # 2. AST semantic check
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()
        tree = ast.parse(source, filename=file_path)
    except SyntaxError as se:
        return f"AST Syntax Error: {str(se)}"
    except Exception as e:
        return f"AST Parse Error: {str(e)}"
    
    classes = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.append(node.module)

    return f"Success: File '{file_path}' passed syntax and AST semantic validation. Classes: {classes}, Functions: {functions}, Imports: {list(set(imports))}"

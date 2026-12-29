from smolagents import tool
import os
import ast

@tool
def extract_codebase_signatures(directory_path: str = ".") -> str:
    """Scan and extract all function and method signatures from Python files in the given directory using AST.

    Args:
        directory_path: Root directory path to scan.
    """
    signatures = []
    for root, dirs, files in os.walk(directory_path):
        if any(skip in root for skip in ['.git', '__pycache__', 'venv', '.venv', 'node_modules', 'data', 'projects']):
            continue
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        tree = ast.parse(f.read(), filename=file_path)
                    for node in ast.walk(tree):
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            args = []
                            for arg in node.args.args:
                                arg_str = arg.arg
                                if arg.annotation:
                                    try:
                                        arg_str += f": {ast.unparse(arg.annotation)}"
                                    except Exception:
                                        pass
                                args.append(arg_str)
                            returns = ""
                            if node.returns:
                                try:
                                    returns = f" -> {ast.unparse(node.returns)}"
                                except Exception:
                                    pass
                            sig = f"def {node.name}({', '.join(args)}){returns} [in {file_path}]"
                            signatures.append(sig)
                except Exception:
                    pass
    return "\n".join(signatures)

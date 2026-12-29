from smolagents import tool
import ast

@tool
def analyze_python_script(script_path_or_code: str, is_code_string: bool = False) -> str:
    """Analyze a Python script or code string using the `ast` module to detect undefined variables, syntax issues, and potential runtime problems before execution.

    Args:
        script_path_or_code: Either the file path to a Python script, or the raw Python source code string.
        is_code_string: Set to True if script_path_or_code is raw code rather than a file path.
    """
    if is_code_string:
        code = script_path_or_code
    else:
        try:
            with open(script_path_or_code, 'r', encoding='utf-8') as f:
                code = f.read()
        except Exception as e:
            return f"Error reading file {script_path_or_code}: {e}"

    try:
        tree = ast.parse(code)
    except SyntaxError as se:
        return f"SyntaxError: {se.msg} at line {se.lineno}, column {se.offset}"

    # Simple static analysis for undefined variables
    # We collect all assigned/defined names and referenced names in scopes
    defined_names = set(dir(__builtins__)) | {'__name__', '__file__', '__doc__'}
    referenced_names = set()
    assignments = set()

    class ScopeVisitor(ast.NodeVisitor):
        def __init__(self):
            self.scopes = [set(dir(__builtins__)) | {'__name__', '__file__', '__doc__', 'self'}]

        def visit_FunctionDef(self, node):
            self.scopes.append(set())
            # Function arguments are defined in local scope
            for arg in node.args.args + node.args.posonlyargs + node.args.kwonlyargs:
                self.scopes[-1].add(arg.arg)
            if node.args.vararg:
                self.scopes[-1].add(node.args.vararg.arg)
            if node.args.kwarg:
                self.scopes[-1].add(node.args.kwarg.arg)
            self.generic_visit(node)
            self.scopes.pop()

        def visit_ClassDef(self, node):
            self.scopes.append({node.name})
            self.generic_visit(node)
            self.scopes.pop()

        def visit_Assign(self, node):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.scopes[-1].add(target.id)
            self.generic_visit(node)

        def visit_AnnAssign(self, node):
            if isinstance(node.target, ast.Name):
                self.scopes[-1].add(node.target.id)
            self.generic_visit(node)

        def visit_For(self, node):
            if isinstance(node.target, ast.Name):
                self.scopes[-1].add(node.target.id)
            self.generic_visit(node)

        def visit_Import(self, node):
            for alias in node.names:
                name = alias.asname or alias.name.split('.')[0]
                self.scopes[-1].add(name)
            self.generic_visit(node)

        def visit_ImportFrom(self, node):
            for alias in node.names:
                name = alias.asname or alias.name
                self.scopes[-1].add(name)
            self.generic_visit(node)

        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load):
                # Check if name is defined in any active scope
                is_defined = any(node.id in scope for scope in self.scopes)
                if not is_defined:
                    undefined_references.append((node.id, node.lineno, node.col_offset))
            elif isinstance(node.ctx, ast.Store):
                self.scopes[-1].add(node.id)
            self.generic_visit(node)

    undefined_references = []
    visitor = ScopeVisitor()
    visitor.visit(tree)

    report = []
    report.endswith = lambda x: report.append(x) # helper
    report_lines = [
        "=== Python AST Static Analysis Report ===",
        f"Status: Parsed successfully.",
        f"Potential Undefined Variables / References found: {len(undefined_references)}"
    ]
    for var, line, col in undefined_references:
        report_lines.append(f"  - Variable '{var}' referenced at line {line}, col {col} without clear prior definition.")

    return "\n".join(report_lines)

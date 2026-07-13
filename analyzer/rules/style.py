import ast
import re

SNAKE_CASE_RE = re.compile(r'^[a-z_][a-z0-9_]*$')
PASCAL_CASE_RE = re.compile(r'^[A-Z][a-zA-Z0-9]*$')
MAGIC_NUMBER_EXCEPTIONS = {0, 1, -1, 2, 100}

def check_style(code, filename):
    """
    Analyzes Python AST for style violations:
    1. Function naming conventions (snake_case)
    2. Class naming conventions (PascalCase)
    3. Unused imports
    4. Missing docstrings in public functions
    5. Magic numbers in expressions/comparisons
    """
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return issues

    imported_names = {}  # name -> import node
    used_names = set()

    # Walk the tree to collect imports and name usage
    for node in ast.walk(tree):
        # Collect imports
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name.split('.')[0]
                imported_names[name] = node
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                name = alias.asname or alias.name
                imported_names[name] = node
        # Collect name usages (in load context)
        elif isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Load):
                used_names.add(node.id)

    # 1. Check unused imports
    for name, import_node in imported_names.items():
        if name not in used_names:
            issues.append({
                'file': filename,
                'line': import_node.lineno,
                'column': getattr(import_node, 'col_offset', 0),
                'severity': 'minor',
                'category': 'style',
                'message': f"Unused import '{name}'",
                'recommendation': f"Remove unused import '{name}' to clean up code."
            })

    # Walk again for functions, classes, and magic numbers
    for node in ast.walk(tree):
        # 2. Function names must be snake_case
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            func_name = node.name
            # Allow dunder/magic methods
            if not (func_name.startswith('__') and func_name.endswith('__')):
                if not SNAKE_CASE_RE.match(func_name):
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'column': node.col_offset,
                        'severity': 'minor',
                        'category': 'style',
                        'message': f"Function name '{func_name}' is not in snake_case format",
                        'recommendation': f"Rename function to follow snake_case naming style (e.g. {func_name.lower()})."
                    })

            # 3. Missing docstrings in public functions (not starting with _)
            if not func_name.startswith('_'):
                doc = ast.get_docstring(node)
                if not doc:
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'column': node.col_offset,
                        'severity': 'minor',
                        'category': 'style',
                        'message': f"Missing docstring in public function '{func_name}'",
                        'recommendation': f"Add a docstring describing the purpose, parameters, and return value of '{func_name}'."
                    })

        # 4. Class names must be PascalCase
        elif isinstance(node, ast.ClassDef):
            class_name = node.name
            if not PASCAL_CASE_RE.match(class_name):
                issues.append({
                    'file': filename,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'severity': 'minor',
                    'category': 'style',
                    'message': f"Class name '{class_name}' is not in PascalCase format",
                    'recommendation': f"Rename class to follow PascalCase naming style (e.g. CamelCase)."
                })

        # 5. Magic numbers
        # Find numeric constants inside operations, comparisons, or function calls
        elif isinstance(node, (ast.Compare, ast.BinOp, ast.Call)):
            # Helper to inspect numeric constants
            def inspect_constant(val_node):
                if isinstance(val_node, ast.Constant) and isinstance(val_node.value, (int, float)):
                    val = val_node.value
                    if val not in MAGIC_NUMBER_EXCEPTIONS:
                        issues.append({
                            'file': filename,
                            'line': val_node.lineno,
                            'column': val_node.col_offset,
                            'severity': 'info',
                            'category': 'style',
                            'message': f"Magic number '{val}' is used directly",
                            'recommendation': "Assign this magic number to a descriptive constant variable at the top of the file/class instead of using it directly."
                        })
            
            # For Compare: check left and comparators
            if isinstance(node, ast.Compare):
                inspect_constant(node.left)
                for comp in node.comparators:
                    inspect_constant(comp)
            # For BinOp: check left and right
            elif isinstance(node, ast.BinOp):
                inspect_constant(node.left)
                inspect_constant(node.right)
            # For Call: check arguments
            elif isinstance(node, ast.Call):
                for arg in node.args:
                    inspect_constant(arg)

    return issues

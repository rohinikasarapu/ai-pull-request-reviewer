import ast
import re
from analyzer.rules.complexity import get_cyclomatic_complexity, get_max_nesting_depth

def get_indentation(line):
    """Returns the number of leading spaces/tabs for a line."""
    count = 0
    for char in line:
        if char == ' ':
            count += 1
        elif char == '\t':
            count += 4  # treat tab as 4 spaces
        else:
            break
    return count

def extract_features(code, filename="<string>"):
    """
    Extracts 29 features from Python code.
    Returns a dictionary of feature names to numeric values.
    """
    lines = code.splitlines()
    total_lines = len(lines)
    blank_lines = sum(1 for line in lines if not line.strip())
    
    # Comment lines (lines starting with # after optional whitespace)
    comment_lines = sum(1 for line in lines if line.strip().startswith('#'))
    
    non_blank_lines = [line for line in lines if line.strip()]
    avg_line_length = (sum(len(line) for line in non_blank_lines) / len(non_blank_lines)) if non_blank_lines else 0
    max_line_length = max(len(line) for line in lines) if lines else 0
    
    indents = [get_indentation(line) for line in non_blank_lines]
    max_indent = max(indents) if indents else 0
    avg_indent = (sum(indents) / len(indents)) if indents else 0

    # Count TODO/FIXME in comments (text-based)
    todo_count = len(re.findall(r'#.*?\b(TODO|FIXME)\b', code, re.IGNORECASE))

    # Initialize AST features with default 0
    has_syntax_error = 0
    num_functions = 0
    num_classes = 0
    num_imports = 0
    num_if = 0
    num_for = 0
    num_while = 0
    num_try = 0
    num_except = 0
    num_return = 0
    num_assert = 0
    max_complexity = 0
    avg_complexity = 0
    max_func_length = 0
    avg_func_length = 0
    max_nesting = 0
    bare_except_count = 0
    eval_count = 0
    exec_count = 0
    print_count = 0
    hardcoded_string_count = 0

    try:
        tree = ast.parse(code)
        
        # AST is parsed successfully. Walk the tree to compute features.
        complexities = []
        func_lengths = []
        nestings = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                num_functions += 1
                
                # Complexity
                c = get_cyclomatic_complexity(node)
                complexities.append(c)
                
                # Nesting
                n = get_max_nesting_depth(node)
                nestings.append(n)
                
                # Length
                if hasattr(node, 'end_lineno') and node.end_lineno:
                    length = node.end_lineno - node.lineno + 1
                else:
                    all_lines = [child.lineno for child in ast.walk(node) if hasattr(child, 'lineno')]
                    length = max(all_lines) - min(all_lines) + 1 if all_lines else 1
                func_lengths.append(length)
                
            elif isinstance(node, ast.ClassDef):
                num_classes += 1
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                num_imports += 1
            elif isinstance(node, ast.If):
                num_if += 1
            elif isinstance(node, (ast.For, ast.AsyncFor)):
                num_for += 1
            elif isinstance(node, ast.While):
                num_while += 1
            elif isinstance(node, ast.Try):
                num_try += 1
            elif isinstance(node, ast.ExceptHandler):
                num_except += 1
                # Bare except
                if node.type is None:
                    bare_except_count += 1
            elif isinstance(node, ast.Return):
                num_return += 1
            elif isinstance(node, ast.Assert):
                num_assert += 1
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id == 'eval':
                        eval_count += 1
                    elif node.func.id == 'exec':
                        exec_count += 1
                    elif node.func.id == 'print':
                        print_count += 1
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                # Hardcoded string assignment
                if isinstance(node, ast.Assign):
                    val_node = node.value
                else:
                    val_node = node.value
                if val_node and isinstance(val_node, ast.Constant) and isinstance(val_node.value, str):
                    hardcoded_string_count += 1

        # Aggregated stats
        if complexities:
            max_complexity = max(complexities)
            avg_complexity = sum(complexities) / len(complexities)
        if nestings:
            max_nesting = max(nestings)
        if func_lengths:
            max_func_length = max(func_lengths)
            avg_func_length = sum(func_lengths) / len(func_lengths)

    except SyntaxError:
        has_syntax_error = 1

    return {
        'total_lines': total_lines,
        'blank_lines': blank_lines,
        'comment_lines': comment_lines,
        'avg_line_length': avg_line_length,
        'max_line_length': max_line_length,
        'max_indent': max_indent,
        'avg_indent': avg_indent,
        'has_syntax_error': has_syntax_error,
        'num_functions': num_functions,
        'num_classes': num_classes,
        'num_imports': num_imports,
        'num_if': num_if,
        'num_for': num_for,
        'num_while': num_while,
        'num_try': num_try,
        'num_except': num_except,
        'num_return': num_return,
        'num_assert': num_assert,
        'max_complexity': max_complexity,
        'avg_complexity': avg_complexity,
        'max_func_length': max_func_length,
        'avg_func_length': avg_func_length,
        'max_nesting': max_nesting,
        'bare_except_count': bare_except_count,
        'eval_count': eval_count,
        'exec_count': exec_count,
        'todo_count': todo_count,
        'print_count': print_count,
        'hardcoded_string_count': hardcoded_string_count
    }

def get_feature_names():
    return [
        'total_lines', 'blank_lines', 'comment_lines', 'avg_line_length', 'max_line_length',
        'max_indent', 'avg_indent', 'has_syntax_error', 'num_functions', 'num_classes',
        'num_imports', 'num_if', 'num_for', 'num_while', 'num_try', 'num_except',
        'num_return', 'num_assert', 'max_complexity', 'avg_complexity', 'max_func_length',
        'avg_func_length', 'max_nesting', 'bare_except_count', 'eval_count', 'exec_count',
        'todo_count', 'print_count', 'hardcoded_string_count'
    ]

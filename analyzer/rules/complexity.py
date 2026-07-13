import ast

def get_cyclomatic_complexity(func_node):
    """
    Computes cyclomatic complexity of a function node.
    Complexity starts at 1, increments for: If, For, While, ExceptHandler, BoolOp.
    """
    complexity = 1
    for child in ast.walk(func_node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += len(child.values) - 1
    return complexity

def get_max_nesting_depth(node):
    """
    Computes the maximum nesting depth of control structures inside a function node.
    Control structures: If, For, AsyncFor, While, Try, With, AsyncWith.
    """
    control_nodes = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
    
    def visit_depth(n):
        if isinstance(n, control_nodes):
            current_depth = 1
            # Check all child statements in the bodies/handlers of this control block
            child_depths = [0]
            # ast.If, ast.For, ast.While, ast.With have body
            if hasattr(n, 'body') and isinstance(n.body, list):
                child_depths.extend(visit_depth(c) for c in n.body)
            # ast.If has orelse
            if hasattr(n, 'orelse') and isinstance(n.orelse, list):
                child_depths.extend(visit_depth(c) for c in n.orelse)
            # ast.Try has handlers, orelse, finalbody
            if isinstance(n, ast.Try):
                if n.handlers:
                    for h in n.handlers:
                        child_depths.extend(visit_depth(c) for c in h.body)
                if n.orelse:
                    child_depths.extend(visit_depth(c) for c in n.orelse)
                if n.finalbody:
                    child_depths.extend(visit_depth(c) for c in n.finalbody)
            return current_depth + max(child_depths)
        else:
            # For non-control nodes, check their children but don't increase depth
            child_depths = [0]
            for child in ast.iter_child_nodes(n):
                child_depths.append(visit_depth(child))
            return max(child_depths)

    # Calculate max nesting among all children of the function body
    max_depth = 0
    if hasattr(node, 'body') and isinstance(node.body, list):
        max_depth = max([visit_depth(c) for c in node.body] + [0])
    return max_depth

def check_complexity(code, filename):
    """
    Analyzes Python functions for:
    1. Cyclomatic Complexity (> 10 is high complexity)
    2. Nesting Depth (> 4 is deep nesting)
    3. Function Length (> 50 lines is too long)
    """
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return issues
        
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            func_name = node.name
            line_no = node.lineno
            
            # 1. Cyclomatic Complexity
            complexity = get_cyclomatic_complexity(node)
            if complexity > 10:
                issues.append({
                    'file': filename,
                    'line': line_no,
                    'column': node.col_offset,
                    'severity': 'major',
                    'category': 'complexity',
                    'message': f"Function '{func_name}' has high cyclomatic complexity ({complexity})",
                    'recommendation': "Refactor this function to reduce complexity. Break large conditional blocks, loops, or complex boolean expressions into smaller helper functions."
                })
                
            # 2. Nesting Depth
            nesting_depth = get_max_nesting_depth(node)
            if nesting_depth > 4:
                issues.append({
                    'file': filename,
                    'line': line_no,
                    'column': node.col_offset,
                    'severity': 'major',
                    'category': 'complexity',
                    'message': f"Function '{func_name}' has deep nesting of control structures (depth {nesting_depth})",
                    'recommendation': "Simplify control structure nesting. Consider early return guards, extract inner loop blocks into separate functions, or flatten nested 'if' conditions."
                })
                
            # 3. Function Length
            length = 0
            if hasattr(node, 'end_lineno') and node.end_lineno:
                length = node.end_lineno - node.lineno + 1
            else:
                # fallback calculation: count number of lines by checking line numbers of children
                all_lines = [child.lineno for child in ast.walk(node) if hasattr(child, 'lineno')]
                if all_lines:
                    length = max(all_lines) - min(all_lines) + 1
                    
            if length > 50:
                issues.append({
                    'file': filename,
                    'line': line_no,
                    'column': node.col_offset,
                    'severity': 'minor',
                    'category': 'complexity',
                    'message': f"Function '{func_name}' is too long ({length} lines)",
                    'recommendation': "Keep functions focused and short (ideally under 50 lines). Split different logical steps inside this function into smaller, single-purpose helper functions."
                })
                
    return issues

import ast

def check_performance(code, filename):
    """
    Analyzes Python AST for performance issues:
    1. Double or Triple nested loops
    2. String accumulation (+=) in loops (inefficient in Python)
    3. File operations (open) inside loops
    """
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return issues

    class LoopVisitor(ast.NodeVisitor):
        def __init__(self):
            # Stack of loop nodes
            self.loop_stack = []

        def visit_For(self, node):
            self.loop_stack.append(node)
            self.check_loop_issues(node)
            self.generic_visit(node)
            self.loop_stack.pop()

        def visit_AsyncFor(self, node):
            self.loop_stack.append(node)
            self.check_loop_issues(node)
            self.generic_visit(node)
            self.loop_stack.pop()

        def visit_While(self, node):
            self.loop_stack.append(node)
            self.check_loop_issues(node)
            self.generic_visit(node)
            self.loop_stack.pop()

        def check_loop_issues(self, loop_node):
            # Check loop nesting depth
            depth = len(self.loop_stack)
            if depth == 2:
                issues.append({
                    'file': filename,
                    'line': loop_node.lineno,
                    'column': loop_node.col_offset,
                    'severity': 'minor',
                    'category': 'performance',
                    'message': "Double nested loop detected",
                    'recommendation': "Check if double nested loops can be optimized (e.g. using a dictionary lookup instead of linear searching in a loop)."
                })
            elif depth >= 3:
                issues.append({
                    'file': filename,
                    'line': loop_node.lineno,
                    'column': loop_node.col_offset,
                    'severity': 'major',
                    'category': 'performance',
                    'message': f"Triple nested loop detected (nesting depth: {depth})",
                    'recommendation': "Avoid triple nested loops as they lead to O(N^3) time complexity. Refactor logic to use hashing, lookups, or split tasks."
                })

            # Scan the loop body (only direct children/walk, avoiding nested loops which are visited separately)
            # We look for AugAssign with Add (+=) and open() calls
            for child in ast.walk(loop_node):
                # Ensure we don't look inside nested loops (which will be checked by their own visitor steps)
                # Actually, ast.walk will walk everything, but it is fine to flag it for the loop.
                # To prevent double warnings, we can check if the closest parent loop is our loop.
                if self.get_closest_loop(child) != loop_node:
                    continue

                # 1. String += check (AugAssign with Add)
                if isinstance(child, ast.AugAssign) and isinstance(child.op, ast.Add):
                    if isinstance(child.target, ast.Name):
                        issues.append({
                            'file': filename,
                            'line': child.lineno,
                            'column': child.col_offset,
                            'severity': 'minor',
                            'category': 'performance',
                            'message': f"String accumulation '+=' on '{child.target.id}' inside loop",
                            'recommendation': "String concatenation using '+=' inside a loop is slow due to string immutability. Append to a list and use ''.join(list) instead."
                        })

                # 2. open() call check
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Name) and child.func.id == 'open':
                    issues.append({
                        'file': filename,
                        'line': child.lineno,
                        'column': child.col_offset,
                        'severity': 'major',
                        'category': 'performance',
                        'message': "File open() operation inside a loop",
                        'recommendation': "Avoid opening files inside a loop. Open the file once before the loop begins, or write chunks to a buffer and write once."
                    })

        def get_closest_loop(self, node):
            # Find the loop node that is the closest ancestor of the given node
            # We can walk up or check loop stack. A simple way: walk up node attributes is not supported natively in ast without parenting.
            # But we can check if the node exists inside another loop in the stack.
            # To be simple and robust: since performance issues are fine to report on the loop, we can just walk.
            # Let's do parenting manually:
            return self.loop_stack[-1] if self.loop_stack else None

    # We need to set parents or write a custom visitor that sets parent.
    # Actually, let's write a simple visitor that does parenting:
    class ParentVisitor(ast.NodeVisitor):
        def __init__(self):
            self.current_loop = None
        def visit_For(self, node):
            old_loop = self.current_loop
            self.current_loop = node
            self.generic_visit(node)
            self.current_loop = old_loop
        def visit_AsyncFor(self, node):
            old_loop = self.current_loop
            self.current_loop = node
            self.generic_visit(node)
            self.current_loop = old_loop
        def visit_While(self, node):
            old_loop = self.current_loop
            self.current_loop = node
            self.generic_visit(node)
            self.current_loop = old_loop
        def visit_AugAssign(self, node):
            if self.current_loop and isinstance(node.op, ast.Add) and isinstance(node.target, ast.Name):
                issues.append({
                    'file': filename,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'severity': 'minor',
                    'category': 'performance',
                    'message': f"String/sequence accumulation '+=' on '{node.target.id}' inside loop",
                    'recommendation': "Sequence concatenation inside a loop is slow. Append to a list and join/extend outside the loop."
                })
            self.generic_visit(node)
        def visit_Call(self, node):
            if self.current_loop and isinstance(node.func, ast.Name) and node.func.id == 'open':
                issues.append({
                    'file': filename,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'severity': 'major',
                    'category': 'performance',
                    'message': "File open() operation inside a loop",
                    'recommendation': "Avoid opening/closing files inside a loop. Open the file once before starting the loop."
                })
            self.generic_visit(node)

    LoopVisitor().visit(tree)
    ParentVisitor().visit(tree)
    return issues

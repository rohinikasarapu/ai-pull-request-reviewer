import ast
import builtins

BUILTINS = set(dir(builtins)) | {'self', 'cls', '__file__', '__name__', '__path__', '__doc__'}

def check_errors(code, filename):
    """
    Scans the AST of Python code for logical errors:
    1. Undefined variables
    2. Unreachable code (statements after return/raise/break/continue)
    3. Index error patterns (e.g. loop index over range(len(x) + 1) accessing x[i])
    """
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return issues  # syntax_checker will handle this

    # 1. Collect global names (functions, classes, global variables, imports)
    global_names = set(BUILTINS)
    
    class GlobalCollector(ast.NodeVisitor):
        def visit_Import(self, node):
            for alias in node.names:
                global_names.add(alias.asname or alias.name.split('.')[0])
        def visit_ImportFrom(self, node):
            for alias in node.names:
                global_names.add(alias.asname or alias.name)
        def visit_FunctionDef(self, node):
            global_names.add(node.name)
        def visit_AsyncFunctionDef(self, node):
            global_names.add(node.name)
        def visit_ClassDef(self, node):
            global_names.add(node.name)
        def visit_Assign(self, node):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    global_names.add(target.id)
                elif isinstance(target, ast.Tuple) or isinstance(target, ast.List):
                    for elt in target.elts:
                        if isinstance(elt, ast.Name):
                            global_names.add(elt.id)
                            
    GlobalCollector().visit(tree)

    # 2. Scope and Unreachable Checker
    class ErrorVisitor(ast.NodeVisitor):
        def __init__(self):
            self.scope_stack = [global_names]

        def get_locally_defined_names(self, node):
            names = set()
            # Function arguments
            if hasattr(node, 'args'):
                for arg in getattr(node.args, 'posonlyargs', []) + node.args.args + getattr(node.args, 'kwonlyargs', []):
                    names.add(arg.arg)
                if node.args.vararg:
                    names.add(node.args.vararg.arg)
                if node.args.kwarg:
                    names.add(node.args.kwarg.arg)
            
            # Local names (assignments, imports, nested functions/classes)
            class LocalCollector(ast.NodeVisitor):
                def visit_FunctionDef(self, n):
                    names.add(n.name)
                def visit_AsyncFunctionDef(self, n):
                    names.add(n.name)
                def visit_ClassDef(self, n):
                    names.add(n.name)
                def visit_Name(self, n):
                    if isinstance(n.ctx, ast.Store):
                        names.add(n.id)
                def visit_Import(self, n):
                    for alias in n.names:
                        names.add(alias.asname or alias.name.split('.')[0])
                def visit_ImportFrom(self, n):
                    for alias in n.names:
                        names.add(alias.asname or alias.name)
                def visit_ExceptHandler(self, n):
                    if n.name:
                        names.add(n.name)
                    self.generic_visit(n)
            
            collector = LocalCollector()
            for child in node.body:
                collector.visit(child)
            return names

        def visit_FunctionDef(self, node):
            # Create a new local scope
            local_names = self.get_locally_defined_names(node)
            self.scope_stack.append(local_names)
            
            # Check unreachable code in this function
            self.check_unreachable(node.body)
            
            self.generic_visit(node)
            self.scope_stack.pop()

        def visit_AsyncFunctionDef(self, node):
            local_names = self.get_locally_defined_names(node)
            self.scope_stack.append(local_names)
            self.check_unreachable(node.body)
            self.generic_visit(node)
            self.scope_stack.pop()

        def check_unreachable(self, body):
            unreachable = False
            for stmt in body:
                if unreachable:
                    issues.append({
                        'file': filename,
                        'line': stmt.lineno,
                        'column': getattr(stmt, 'col_offset', 0),
                        'severity': 'major',
                        'category': 'logic',
                        'message': "Unreachable code: statements exist after return, raise, break, or continue",
                        'recommendation': "Remove unreachable statements or correct the control flow logic."
                    })
                    break
                if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                    unreachable = True
                # Recurse into nested structures to check their bodies
                if hasattr(stmt, 'body') and isinstance(stmt.body, list):
                    self.check_unreachable(stmt.body)
                if hasattr(stmt, 'orelse') and isinstance(stmt.orelse, list):
                    self.check_unreachable(stmt.orelse)

        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load):
                # Check if the name exists in any active scope
                is_defined = False
                for scope in reversed(self.scope_stack):
                    if node.id in scope:
                        is_defined = True
                        break
                if not is_defined:
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'column': node.col_offset,
                        'severity': 'critical',
                        'category': 'logic',
                        'message': f"Undefined variable '{node.id}' is accessed",
                        'recommendation': f"Ensure that '{node.id}' is defined, imported, or passed as a parameter before use."
                    })
            self.generic_visit(node)

        # Look for index error: range(len(x) + 1) with x[i]
        def visit_For(self, node):
            # Check range(len(list) + 1)
            is_range_len_plus_1 = False
            list_name = None
            loop_var = None
            
            if isinstance(node.target, ast.Name):
                loop_var = node.target.id
                
            if isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name) and node.iter.func.id == 'range':
                if len(node.iter.args) == 1:
                    arg = node.iter.args[0]
                    if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add):
                        left = arg.left
                        right = arg.right
                        # check left is len(x) and right is 1
                        if isinstance(left, ast.Call) and isinstance(left.func, ast.Name) and left.func.id == 'len':
                            if len(left.args) == 1 and isinstance(left.args[0], ast.Name):
                                list_name = left.args[0].id
                                if isinstance(right, ast.Constant) and right.value == 1:
                                    is_range_len_plus_1 = True
                                    
            if is_range_len_plus_1 and list_name and loop_var:
                # Check if list_name is accessed with index loop_var in loop body
                class SubscriptVisitor(ast.NodeVisitor):
                    def __init__(self):
                        self.found_index_error = False
                    def visit_Subscript(self, sub_node):
                        if isinstance(sub_node.value, ast.Name) and sub_node.value.id == list_name:
                            if isinstance(sub_node.slice, ast.Name) and sub_node.slice.id == loop_var:
                                self.found_index_error = True
                        self.generic_visit(sub_node)
                
                sv = SubscriptVisitor()
                sv.visit(node)
                if sv.found_index_error:
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'column': node.col_offset,
                        'severity': 'critical',
                        'category': 'logic',
                        'message': f"Potential off-by-one IndexError: loop bounds range(len({list_name}) + 1) will cause an IndexError when index equals len({list_name})",
                        'recommendation': f"Change range(len({list_name}) + 1) to range(len({list_name})) to iterate safely."
                    })
                    
            self.generic_visit(node)

    visitor = ErrorVisitor()
    visitor.visit(tree)
    return issues

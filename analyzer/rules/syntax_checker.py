import ast

def check_syntax(code, filename):
    """
    Checks the syntax of Python code.
    Returns a list containing a critical issue if a SyntaxError is found, otherwise empty list.
    """
    issues = []
    try:
        ast.parse(code, filename=filename)
    except SyntaxError as e:
        issues.append({
            'file': filename,
            'line': e.lineno or 1,
            'column': e.offset or 0,
            'severity': 'critical',
            'category': 'syntax',
            'message': f"Syntax Error: {e.msg}",
            'recommendation': "Fix the syntax error so the code can compile and run. Check for missing brackets, incorrect indentation, or spelling mistakes."
        })
    return issues

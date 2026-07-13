import ast
import re

SECRET_KEYWORDS = re.compile(r'(password|secret|api_key|token|private_key|auth_key|passwd|apikey)', re.IGNORECASE)
SQL_KEYWORDS = re.compile(r'\b(select|insert|update|delete|drop|union|alter|create)\b', re.IGNORECASE)
DANGEROUS_FUNCTIONS = {'eval', 'exec', 'compile', '__import__'}
INSECURE_RANDOM_ATTRS = {'random', 'randint', 'choice', 'randrange', 'uniform'}

def check_security(code, filename):
    """
    Analyzes Python AST for security vulnerabilities:
    1. Hardcoded secrets in variables
    2. SQL Injection risks (string concatenation or f-strings with SQL queries)
    3. Dangerous functions (eval, exec, compile, __import__)
    4. Insecure random generation for security purposes
    """
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return issues

    for node in ast.walk(tree):
        # 1. Hardcoded secrets in variable assignments
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and SECRET_KEYWORDS.search(target.id):
                    # Check if value is a string literal (non-empty)
                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and node.value.value.strip():
                        issues.append({
                            'file': filename,
                            'line': node.lineno,
                            'column': node.col_offset,
                            'severity': 'critical',
                            'category': 'security',
                            'message': f"Hardcoded secret/credential found in variable '{target.id}'",
                            'recommendation': "Remove the hardcoded secret. Load secrets from environment variables, a config file, or a secret manager."
                        })
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and SECRET_KEYWORDS.search(node.target.id):
                if node.value and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and node.value.value.strip():
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'column': node.col_offset,
                        'severity': 'critical',
                        'category': 'security',
                        'message': f"Hardcoded secret/credential found in variable '{node.target.id}'",
                        'recommendation': "Remove the hardcoded secret. Load secrets from environment variables or a secret manager."
                    })

        # 2. SQL injection
        # Look for f-string (JoinedStr) containing SQL keywords
        if isinstance(node, ast.JoinedStr):
            # Check if any text part contains SQL keywords
            has_sql = False
            for val in node.values:
                if isinstance(val, ast.Constant) and isinstance(val.value, str):
                    if SQL_KEYWORDS.search(val.value):
                        has_sql = True
                        break
            if has_sql:
                issues.append({
                    'file': filename,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'severity': 'critical',
                    'category': 'security',
                    'message': "Potential SQL Injection: f-string formatting inside SQL query structure",
                    'recommendation': "Use parameterized queries or prepared statements instead of formatting variables directly into SQL strings."
                })

        # Look for string concatenation in BinOp Add where one side contains SQL keyword
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            has_sql = False
            # Check left or right is string with SQL keywords
            if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str) and SQL_KEYWORDS.search(node.left.value):
                has_sql = True
            elif isinstance(node.right, ast.Constant) and isinstance(node.right.value, str) and SQL_KEYWORDS.search(node.right.value):
                has_sql = True
                
            if has_sql:
                issues.append({
                    'file': filename,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'severity': 'critical',
                    'category': 'security',
                    'message': "Potential SQL Injection: string concatenation in SQL query",
                    'recommendation': "Use parameterized queries/prepared statements instead of concatenating raw values into SQL strings."
                })

        # 3. Dangerous functions
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in DANGEROUS_FUNCTIONS:
                issues.append({
                    'file': filename,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'severity': 'critical',
                    'category': 'security',
                    'message': f"Use of dangerous function '{node.func.id}()'",
                    'recommendation': f"Avoid calling '{node.func.id}()' as it executes arbitrary code or compiles input dynamically, creating security risks. Rewrite logic using safer alternatives."
                })

        # 4. Insecure random
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == 'random':
                if node.func.attr in INSECURE_RANDOM_ATTRS:
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'column': node.col_offset,
                        'severity': 'major',
                        'category': 'security',
                        'message': f"Insecure random method 'random.{node.func.attr}()' is used",
                        'recommendation': "For security-sensitive or cryptographic operations (like token generation), use the 'secrets' module instead of 'random'."
                    })

    return issues

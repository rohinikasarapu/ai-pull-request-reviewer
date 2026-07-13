import re

JAVA_SECRET_RE = re.compile(r'\b(password|secret|api_key|token|passwd|credential)\s*=\s*"([^"]{4,})"', re.IGNORECASE)
JAVA_SQL_CONCAT_RE = re.compile(r'\b(select|insert|update|delete|drop)\b.*?\+.*?', re.IGNORECASE)
CMD_EXEC_RE = re.compile(r'Runtime\.getRuntime\(\)\.exec\s*\(')
DESERIALIZE_RE = re.compile(r'\bnew\s+ObjectInputStream\b')
PRINT_RE = re.compile(r'\bSystem\.out\.print(ln)?\b')
IMPORT_RE = re.compile(r'^import\s+([\w\.]+);', re.MULTILINE)
GENERIC_CATCH_RE = re.compile(r'\bcatch\s*\(\s*(Exception|Throwable)\s+\w+\s*\)')
EMPTY_CATCH_RE = re.compile(r'\bcatch\s*\(\s*\w+\s+\w+\s*\)\s*\{\s*\}')

def strip_comments(code):
    # Remove block comments /* */
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    # Remove line comments //
    code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
    return code

def get_java_nesting_depth(code):
    max_depth = 0
    current_depth = 0
    for char in code:
        if char == '{':
            current_depth += 1
            if current_depth > max_depth:
                max_depth = current_depth
        elif char == '}':
            current_depth = max(0, current_depth - 1)
    return max_depth

def check_java(code, filename):
    """
    Java rules analysis.
    """
    issues = []
    lines = code.splitlines()
    clean_code = strip_comments(code)

    # 1. Nesting Depth Check
    max_depth = get_java_nesting_depth(clean_code)
    if max_depth > 5:
        issues.append({
            'file': filename,
            'line': 1,
            'column': 0,
            'severity': 'major',
            'category': 'complexity',
            'message': f"Deep nesting depth detected ({max_depth} levels)",
            'recommendation': "Simplify control structure nesting. Extract code blocks into smaller methods."
        })

    # 2. Imports Check
    # Find all imported classes
    imports = []
    for match in IMPORT_RE.finditer(code):
        full_import = match.group(1)
        # Class name is the last component
        class_name = full_import.split('.')[-1]
        if class_name != '*':
            imports.append((class_name, match.start()))

    for class_name, pos in imports:
        # Check if the class is used in clean_code (excluding imports)
        occurrences = re.findall(rf'\b{class_name}\b', clean_code)
        if len(occurrences) <= 1:
            line_no = code[:pos].count('\n') + 1
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'style',
                'message': f"Unused import '{class_name}'",
                'recommendation': f"Remove unused import '{class_name}' to keep the import list clean."
            })

    # 3. Class and Method Naming check
    # Check Class names (PascalCase)
    class_match = re.search(r'\b(?:class|interface|enum)\s+(\w+)\b', clean_code)
    if class_match:
        class_name = class_match.group(1)
        if not re.match(r'^[A-Z][a-zA-Z0-9]*$', class_name):
            issues.append({
                'file': filename,
                'line': code[:class_match.start()].count('\n') + 1,
                'column': 0,
                'severity': 'minor',
                'category': 'style',
                'message': f"Class name '{class_name}' does not follow PascalCase naming convention",
                'recommendation': "Rename the class starting with an uppercase letter, following camelCase format (e.g. MyClass)."
            })

    # Check Method names (camelCase)
    # Simple regex for method declarations: [modifiers] [returnType] [methodName]([args]) {
    method_decl_re = re.compile(r'\b(?:public|private|protected|static|final|\s)+\s+[\w<>[\]]+\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w,\s]+)?\s*\{')
    for match in method_decl_re.finditer(clean_code):
        method_name = match.group(1)
        # Ignore constructors (which are same as class name) and main
        if class_match and method_name == class_match.group(1):
            continue
        if method_name in ('main', 'toString', 'hashCode', 'equals'):
            continue
        if not re.match(r'^[a-z][a-zA-Z0-9]*$', method_name):
            line_no = code[:match.start()].count('\n') + 1
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'style',
                'message': f"Method name '{method_name}' does not follow camelCase naming convention",
                'recommendation': f"Rename method to start with a lowercase letter (e.g. {method_name[0].lower() + method_name[1:]})."
            })

    # 4. Line by line regex checks
    for idx, line in enumerate(lines):
        line_no = idx + 1
        stripped = line.strip()

        # Skip comment lines
        if stripped.startswith('//') or stripped.startswith('*') or stripped.startswith('/*'):
            continue

        # Hardcoded credentials
        sec_match = JAVA_SECRET_RE.search(stripped)
        if sec_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': sec_match.start(),
                'severity': 'critical',
                'category': 'security',
                'message': f"Hardcoded credential/secret assigned to variable '{sec_match.group(1)}'",
                'recommendation': "Do not store secrets in source code. Load credentials from environment variables or a configuration server."
            })

        # SQL Injection
        if JAVA_SQL_CONCAT_RE.search(stripped) and '+' in stripped:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Potential SQL Injection: SQL query built using string concatenation",
                'recommendation': "Use PreparedStatement with placeholders (?) to run parameterized queries instead of string concatenation."
            })

        # Command injection
        if CMD_EXEC_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Use of Runtime.exec() for executing shell commands",
                'recommendation': "Avoid calling shell commands via Runtime.exec(). If unavoidable, ensure parameters are strictly validated and sanitized."
            })

        # Deserialization
        if DESERIALIZE_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "ObjectInputStream deserialization of untrusted data",
                'recommendation': "Deserializing raw Java ObjectInputStream objects can lead to Remote Code Execution (RCE) vulnerabilities. Use safer formats like JSON/XML, or implement validation filters."
            })

        # System.out.println
        if PRINT_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'info',
                'category': 'style',
                'message': "Direct print statement 'System.out.print()' is used",
                'recommendation': "Use a logging framework (like Logback or SLF4J) instead of System.out.println() for better control of log outputs in production."
            })

        # Generic catch
        if GENERIC_CATCH_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'style',
                'message': "Catching generic Exception or Throwable class",
                'recommendation': "Catch specific exceptions rather than generic Exception/Throwable to handle different error conditions gracefully."
            })

        # Empty catch blocks
        if EMPTY_CATCH_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'logic',
                'message': "Empty catch block: exception is swallowed silently",
                'recommendation': "Do not swallow exceptions. Log the exception or throw a wrapper exception so failures are not hidden."
            })

    # 5. Nested loops and string concat in loops
    # Track curly braces and loop blocks
    idx = 0
    length = len(clean_code)
    in_loop_body = []
    while idx < length:
        # Match loop start
        if clean_code[idx:idx+4] == 'for ' or clean_code[idx:idx+6] == 'while ' or clean_code[idx:idx+4] == 'for(' or clean_code[idx:idx+6] == 'while(':
            brace_pos = clean_code.find('{', idx)
            if brace_pos != -1:
                depth_of_braces = clean_code[:brace_pos].count('{') - clean_code[:brace_pos].count('}')
                in_loop_body.append(depth_of_braces)
                
                active_loops = len(in_loop_body)
                if active_loops == 2:
                    line_no = code[:idx].count('\n') + 1
                    issues.append({
                        'file': filename,
                        'line': line_no,
                        'column': 0,
                        'severity': 'minor',
                        'category': 'performance',
                        'message': "Double nested loop detected",
                        'recommendation': "Optimize nested loops to prevent performance issues."
                    })
                elif active_loops >= 3:
                    line_no = code[:idx].count('\n') + 1
                    issues.append({
                        'file': filename,
                        'line': line_no,
                        'column': 0,
                        'severity': 'major',
                        'category': 'performance',
                        'message': f"Triple nested loop detected (nesting depth: {active_loops})",
                        'recommendation': "Avoid triple nested loops (O(N^3)). Refactor logic using map lookups."
                    })
            idx += 4
            continue

        if clean_code[idx] == '}':
            current_brace_depth = clean_code[:idx].count('{') - clean_code[:idx].count('}')
            in_loop_body = [d for d in in_loop_body if d < current_brace_depth]

        # String concatenation inside loop
        # Check if += is used inside loop body
        if len(in_loop_body) > 0 and clean_code[idx:idx+2] == '+=':
            # Check if there is string concatenation keyword around, or general +=
            # Usually += on strings is bad, but generally in Java any string concat inside loops is bad (use StringBuilder)
            line_no = code[:idx].count('\n') + 1
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'performance',
                'message': "String concatenation using '+=' inside a loop",
                'recommendation': "String concatenation with '+' or '+=' in loops creates new String objects on every iteration. Use StringBuilder.append() instead."
            })
            idx += 2
            continue

        idx += 1

    return issues

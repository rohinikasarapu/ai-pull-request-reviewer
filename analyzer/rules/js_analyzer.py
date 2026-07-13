import re

SECRET_RE = re.compile(r'\b(password|secret|apiKey|token|privateKey|passwd)\s*[:=]\s*[\'"`]([^\'"`]{4,})[\'"`]', re.IGNORECASE)
EVAL_RE = re.compile(r'\beval\s*\(')
INNER_HTML_RE = re.compile(r'\.innerHTML\s*=')
NEW_FUNCTION_RE = re.compile(r'\bnew\s+Function\s*\(')
VAR_RE = re.compile(r'\bvar\s+[a-zA-Z_]')
CONSOLE_RE = re.compile(r'\bconsole\.log\s*\(')
COERCION_RE = re.compile(r'\s(==|!=)\s')
IMPORT_RE = re.compile(r'\bimport\s+(?:(\w+)|\{\s*([\w\s,]+)\s*\})\s+from\s+[\'"`][^\'"`]+[\'"`]')

def strip_comments(code):
    # Remove block comments /* */
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    # Remove line comments //
    code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
    return code

def get_js_nesting_depth(code):
    # Count nesting depth by tracking curly braces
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

def check_js(code, filename):
    """
    Regex-based analysis for JavaScript & TypeScript.
    """
    issues = []
    lines = code.splitlines()
    clean_code = strip_comments(code)
    
    # 1. Nesting depth check
    max_depth = get_js_nesting_depth(clean_code)
    if max_depth > 5:
        issues.append({
            'file': filename,
            'line': 1,
            'column': 0,
            'severity': 'major',
            'category': 'complexity',
            'message': f"Deep nesting depth detected ({max_depth} levels)",
            'recommendation': "Simplify control structure nesting by using early returns or breaking blocks into separate functions."
        })

    # 2. ES6 Imports check
    # Collect all imported names
    imported_names = []
    for match in IMPORT_RE.finditer(code):
        default_import, named_imports = match.groups()
        if default_import:
            imported_names.append((default_import, match.start()))
        if named_imports:
            for name in named_imports.split(','):
                name = name.strip()
                if name:
                    # handle "as" renaming, e.g., "original as alias"
                    if ' as ' in name:
                        name = name.split(' as ')[1].strip()
                    imported_names.append((name, match.start()))

    # Check if they are used elsewhere in clean_code
    for name, pos in imported_names:
        # Find occurrences of the name (as a whole word)
        occurrences = re.findall(rf'\b{name}\b', clean_code)
        # Import line itself + usages. If only 1 occurrence, it's unused.
        # Wait, clean_code has comments removed, so let's check count in clean_code.
        # An import statement in clean_code counts as 1. If count is 1, it's unused.
        if len(occurrences) <= 1:
            # Find the line number of the import
            line_no = code[:pos].count('\n') + 1
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'style',
                'message': f"Unused ES6 import '{name}'",
                'recommendation': f"Remove the unused import '{name}' to keep the file clean."
            })

    # 3. Line by line regex checks
    for idx, line in enumerate(lines):
        line_no = idx + 1
        stripped = line.strip()
        
        # Skip comment-only lines
        if stripped.startswith('//') or stripped.startswith('*') or stripped.startswith('/*'):
            continue
            
        # Hardcoded secrets
        secret_match = SECRET_RE.search(stripped)
        if secret_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': secret_match.start(),
                'severity': 'critical',
                'category': 'security',
                'message': f"Hardcoded credential/secret found in assignment: '{secret_match.group(1)}'",
                'recommendation': "Do not store credentials in source code. Load them from environment variables or a vault."
            })

        # eval()
        if EVAL_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Dangerous function 'eval()' is called",
                'recommendation': "Avoid eval() as it compiles and runs strings as code, presenting major security risks. Use JSON.parse or secure design patterns."
            })

        # new Function()
        if NEW_FUNCTION_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Dangerous constructor 'new Function()' is used",
                'recommendation': "Avoid 'new Function()' since it behaves similarly to eval() and can run arbitrary input code."
            })

        # innerHTML
        if INNER_HTML_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Assignment to 'innerHTML' detected (potential XSS)",
                'recommendation': "Using innerHTML can expose the application to Cross-Site Scripting (XSS). Use textContent, element.innerText, or DOM manipulation methods instead."
            })

        # var usage
        if VAR_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'style',
                'message': "Variable declared with 'var' instead of 'let' or 'const'",
                'recommendation': "Use 'const' for variables that are not reassigned, and 'let' for variable declarations that change, to ensure correct block scoping."
            })

        # console.log
        if CONSOLE_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'info',
                'category': 'style',
                'message': "Console logging 'console.log()' statement found",
                'recommendation': "Remove console.log() statements before pushing code to production, or use a dedicated logging library."
            })

        # == instead of ===
        coercion_match = COERCION_RE.search(stripped)
        if coercion_match:
            op = coercion_match.group(1)
            issues.append({
                'file': filename,
                'line': line_no,
                'column': coercion_match.start(),
                'severity': 'minor',
                'category': 'style',
                'message': f"Weak comparison operator '{op}' used instead of strict comparison ('{op}=' or '!==')",
                'recommendation': f"Use strict comparison operator '{op}=' to prevent unexpected type coercion bugs."
            })

        # SQL Injection in template literals
        if '`' in stripped and ('$' in stripped or '${' in stripped):
            if re.search(r'\b(select|insert|update|delete|drop|union)\b', stripped, re.IGNORECASE):
                issues.append({
                    'file': filename,
                    'line': line_no,
                    'column': 0,
                    'severity': 'critical',
                    'category': 'security',
                    'message': "Potential SQL Injection: direct variable interpolation in SQL template literal",
                    'recommendation': "Use parameterized database queries rather than embedding variables directly inside SQL query strings."
                })

    # 4. Nested loops and string concat in loops
    # Let's search for loop blocks and check nested loops or += inside them
    # A simple regex search for loop starts: for (const/let/var x of/in/...) or while(...)
    loop_indices = []
    for match in re.finditer(r'\b(for|while)\s*\(', clean_code):
        loop_indices.append(match.start())
        
    # Check if a loop is nested inside another loop
    # Let's count loops that overlap.
    # To find if a loop is nested inside another loop, we can track braces.
    # We walk the code. When we hit a loop, we increment our loop nesting stack.
    # We trace braces to find when a loop scope ends.
    # This is a bit complex in plain text, but we can do a simplified block scan:
    # If there is a loop header, find its body matching braces.
    # Let's write a parser that parses block scopes.
    braces_stack = []
    loops_active = 0
    in_loop_body = [] # list of brace-depths where loops were started
    
    # We scan clean_code character by character
    # To find double/triple nesting and string concat inside loops
    # Let's trace it:
    idx = 0
    length = len(clean_code)
    while idx < length:
        # Check if we are at a loop keyword
        if clean_code[idx:idx+4] == 'for ' or clean_code[idx:idx+6] == 'while ' or clean_code[idx:idx+4] == 'for(' or clean_code[idx:idx+6] == 'while(':
            # Look for opening brace of this loop
            brace_pos = clean_code.find('{', idx)
            if brace_pos != -1:
                # We found a loop. Let's record its opening depth.
                # The brace depth will be the number of open braces before it.
                # Let's check how many loops are active at this moment
                depth_of_braces = clean_code[:brace_pos].count('{') - clean_code[:brace_pos].count('}')
                in_loop_body.append(depth_of_braces)
                
                # If we have multiple loops active:
                active_loops_count = len(in_loop_body)
                if active_loops_count == 2:
                    # Double nested loop
                    # Find line number
                    line_no = code[:idx].count('\n') + 1
                    issues.append({
                        'file': filename,
                        'line': line_no,
                        'column': 0,
                        'severity': 'minor',
                        'category': 'performance',
                        'message': "Double nested loop detected",
                        'recommendation': "Optimize nested loops to avoid O(N^2) complexity. Use map/set lookups if possible."
                    })
                elif active_loops_count >= 3:
                    # Triple nested loop
                    line_no = code[:idx].count('\n') + 1
                    issues.append({
                        'file': filename,
                        'line': line_no,
                        'column': 0,
                        'severity': 'major',
                        'category': 'performance',
                        'message': f"Triple nested loop detected (nesting depth: {active_loops_count})",
                        'recommendation': "Avoid triple nested loops as they can cause severe performance issues (O(N^3)). Refactor logic."
                    })
            idx += 4
            continue
            
        # If we see a close brace, check if it closes any active loops
        if clean_code[idx] == '}':
            current_brace_depth = clean_code[:idx].count('{') - clean_code[:idx].count('}')
            # Any loop body that was started at a depth >= current_brace_depth is closed
            in_loop_body = [d for d in in_loop_body if d < current_brace_depth]
            
        # Check string += in loops
        # If we are inside at least one loop and see "+=" on a line, flag string concat in loops
        if len(in_loop_body) > 0 and clean_code[idx:idx+2] == '+=':
            line_no = code[:idx].count('\n') + 1
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'performance',
                'message': "String or array accumulation using '+=' inside a loop",
                'recommendation': "Appending items using '+=' inside a loop is slow. Consider using Array.push() and Array.join() outside the loop."
            })
            idx += 2
            continue
            
        idx += 1

    return issues

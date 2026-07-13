import re

SECRET_RE = re.compile(r'\b(password|secret|api_key|token|private_key|passwd)\s*[:=]\s*[\'"]([^\'"]{4,})[\'"]', re.IGNORECASE)
DANGEROUS_RE = re.compile(r'\b(eval|exec|system|shell_exec)\s*\(')
TODO_RE = re.compile(r'\b(TODO|FIXME)\b', re.IGNORECASE)
SQL_INTERPOLATION_RE = re.compile(r'\b(select|insert|update|delete|drop)\b.*?(?:\$[a-zA-Z_]|\#\{|\{[a-zA-Z_]|\+[ \t]*[a-zA-Z_])', re.IGNORECASE)

def strip_comments(code):
    # Strip standard comments (//, #, /* */)
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    code = re.sub(r'(//|#).*$', '', code, flags=re.MULTILINE)
    return code

def get_brace_depth(code):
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

def check_generic(code, filename):
    """
    Fallback generic analyzer for languages like Go, Ruby, PHP, C#.
    """
    issues = []
    lines = code.splitlines()
    clean_code = strip_comments(code)

    # 1. File Length Check
    if len(lines) > 500:
        issues.append({
            'file': filename,
            'line': 1,
            'column': 0,
            'severity': 'minor',
            'category': 'complexity',
            'message': f"Large source file ({len(lines)} lines)",
            'recommendation': "Keep file lengths under 500 lines by separating functions and styles into separate modular files."
        })

    # 2. Nesting Depth Check
    max_depth = get_brace_depth(clean_code)
    if max_depth > 6:
        issues.append({
            'file': filename,
            'line': 1,
            'column': 0,
            'severity': 'major',
            'category': 'complexity',
            'message': f"Deep nesting depth detected ({max_depth} levels)",
            'recommendation': "Refactor deep blocks into separate helper routines to flatten indentation."
        })

    # 3. Line-by-line checks
    for idx, line in enumerate(lines):
        line_no = idx + 1
        stripped = line.strip()

        # Skip comment lines
        if stripped.startswith('//') or stripped.startswith('#') or stripped.startswith('*') or stripped.startswith('/*'):
            continue

        # Line length check
        if len(line) > 120:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'info',
                'category': 'style',
                'message': "Line exceeds 120 characters limit",
                'recommendation': "Wrap lines longer than 120 characters to keep code easily viewable on narrow monitors without horizontal scrolling."
            })

        # Hardcoded secrets
        sec_match = SECRET_RE.search(stripped)
        if sec_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': sec_match.start(),
                'severity': 'critical',
                'category': 'security',
                'message': f"Hardcoded credential/secret assigned to variable '{sec_match.group(1)}'",
                'recommendation': "Do not store secrets in source code files. Load them from environment variables."
            })

        # Dangerous function calls
        dang_match = DANGEROUS_RE.search(stripped)
        if dang_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': dang_match.start(),
                'severity': 'critical',
                'category': 'security',
                'message': f"Dangerous function call '{dang_match.group(1)}()'",
                'recommendation': "Avoid calling dynamic execution methods like eval/exec/system as they create command injection vulnerability risk."
            })

        # SQL string interpolation
        if SQL_INTERPOLATION_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Potential SQL Injection: direct variable interpolation in SQL string",
                'recommendation': "Use parameterized database query APIs (like prepared statements) to pass variables safely."
            })

        # TODO comments
        todo_match = TODO_RE.search(stripped)
        if todo_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': todo_match.start(),
                'severity': 'info',
                'category': 'style',
                'message': f"Pending checklist comment: '{todo_match.group(1)}'",
                'recommendation': "Complete the implementation described in the TODO/FIXME comment."
            })

    # 4. Triple Nested Loops (brace counting-based check)
    idx = 0
    length = len(clean_code)
    in_loop_body = []
    while idx < length:
        # Match loop patterns: for/while/foreach
        if clean_code[idx:idx+4] == 'for ' or clean_code[idx:idx+6] == 'while ' or clean_code[idx:idx+4] == 'for(' or clean_code[idx:idx+6] == 'while(' or clean_code[idx:idx+8] == 'foreach ':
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
                        'recommendation': "Check if double loops can be optimized."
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
                        'recommendation': "Avoid O(N^3) complexity from triple nesting. Refactor loop structures."
                    })
            idx += 4
            continue

        if clean_code[idx] == '}':
            current_brace_depth = clean_code[:idx].count('{') - clean_code[:idx].count('}')
            in_loop_body = [d for d in in_loop_body if d < current_brace_depth]

        idx += 1

    return issues

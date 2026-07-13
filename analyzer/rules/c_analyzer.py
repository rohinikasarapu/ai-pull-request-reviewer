import re

GETS_RE = re.compile(r'\bgets\s*\(')
SCANF_UNSAFE_RE = re.compile(r'\b[f]?scanf\s*\([^,]+,\s*[\'"][^%]*%s')
STRCPY_RE = re.compile(r'\bstrcpy\s*\(')
SPRINTF_RE = re.compile(r'\bsprintf\s*\(')
SYSTEM_RE = re.compile(r'\bsystem\s*\(')
SECRET_RE = re.compile(r'\b(password|passwd|secret|api_key|token|key)\b\s*=\s*[\'"][^\'"]{4,}[\'"]', re.IGNORECASE)
MALLOC_RE = re.compile(r'\b(malloc|calloc|realloc)\s*\(')
FREE_RE = re.compile(r'\bfree\s*\(\s*(\w+)\s*\)')
GOTO_RE = re.compile(r'\bgoto\s+\w+;')
TODO_RE = re.compile(r'\b(TODO|FIXME)\b', re.IGNORECASE)

def strip_comments(code):
    # Remove block comments /* */
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    # Remove line comments //
    code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
    return code

def get_c_nesting_depth(code):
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

def check_c(code, filename):
    """
    C/C++ rules-based analysis.
    """
    issues = []
    lines = code.splitlines()
    clean_code = strip_comments(code)

    # 1. Nesting Depth Check
    max_depth = get_c_nesting_depth(clean_code)
    if max_depth > 5:
        issues.append({
            'file': filename,
            'line': 1,
            'column': 0,
            'severity': 'major',
            'category': 'complexity',
            'message': f"Deep nesting depth detected ({max_depth} levels)",
            'recommendation': "Simplify logic or split large control blocks into separate functions to improve readability."
        })

    # 2. Global Memory Leak Check (malloc vs free count)
    malloc_matches = MALLOC_RE.findall(clean_code)
    free_matches = FREE_RE.findall(clean_code)
    if len(malloc_matches) > len(free_matches):
        issues.append({
            'file': filename,
            'line': 1,
            'column': 0,
            'severity': 'major',
            'category': 'security',
            'message': f"Potential memory leak: malloc/calloc/realloc count ({len(malloc_matches)}) exceeds free() count ({len(free_matches)})",
            'recommendation': "Ensure every dynamically allocated memory block is freed before the pointer goes out of scope or the program exits."
        })

    # 3. Malloc without NULL check & Use-after-free
    # Find all malloc assignments, e.g. char *ptr = malloc(...) or ptr = malloc(...)
    malloc_assigns = re.finditer(r'\b(\w+)\s*=\s*(?:\([^)]+\)\s*)?(?:malloc|calloc|realloc)\s*\(', clean_code)
    for m in malloc_assigns:
        ptr_name = m.group(1)
        start_pos = m.start()
        line_no = code[:start_pos].count('\n') + 1

        # Check if ptr_name is checked for NULL or ! in the rest of the code
        # Search for if (ptr == NULL) or if (!ptr) or if (NULL == ptr)
        null_check_pattern = rf'\b{ptr_name}\b\s*(==|!=)\s*NULL|NULL\s*(==|!=)\s*\b{ptr_name}\b|!\s*\b{ptr_name}\b'
        if not re.search(null_check_pattern, clean_code[start_pos:]):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': f"Memory allocation return pointer '{ptr_name}' is not checked for NULL",
                'recommendation': f"Always check if the pointer returned by allocation functions is NULL (e.g. 'if ({ptr_name} == NULL)') before dereferencing it."
            })

    # Use-after-free checking
    # For every free(ptr), check if ptr is used in a statement afterwards
    for f in FREE_RE.finditer(clean_code):
        ptr_name = f.group(1)
        free_pos = f.end()
        line_no = code[:f.start()].count('\n') + 1

        # Look for any reference of ptr_name as a word in clean_code after free_pos
        # Exclude reassignments, e.g., ptr = ... or ptr = NULL (which are safe)
        post_free_code = clean_code[free_pos:]
        
        # Match usages: ptr-> or *ptr or ptr[i] or func(ptr)
        # Exclude assignments: ptr = ...
        # Regex: match ptr_name as word, NOT followed by = (unless it is ==)
        usage_match = re.search(rf'\b{ptr_name}\b\s*(?!=|;)', post_free_code)
        if usage_match:
            # check if it is reassigned later. We can check if '=' follows it.
            # If the usage doesn't start with '=':
            # Let's see if the variable is dereferenced or read:
            use_pos = free_pos + usage_match.start()
            use_line_no = code[:use_pos].count('\n') + 1
            # Check if this usage is a reassignment (e.g., ptr = NULL;)
            assignment_match = re.match(rf'^\s*=\s*(?:NULL|0|\w+)', post_free_code[usage_match.end():])
            if not assignment_match:
                issues.append({
                    'file': filename,
                    'line': use_line_no,
                    'column': 0,
                    'severity': 'critical',
                    'category': 'security',
                    'message': f"Potential Use-After-Free: pointer '{ptr_name}' is referenced after being freed at line {line_no}",
                    'recommendation': f"Do not use pointer '{ptr_name}' after calling free(). Set '{ptr_name} = NULL;' immediately after freeing to prevent use-after-free errors."
                })

    # 4. Line by line checks
    for idx, line in enumerate(lines):
        line_no = idx + 1
        stripped = line.strip()

        # Skip comment lines
        if stripped.startswith('//') or stripped.startswith('*') or stripped.startswith('/*'):
            continue

        # gets()
        if GETS_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Dangerous function 'gets()' used (causes buffer overflows)",
                'recommendation': "The 'gets()' function is highly insecure and obsolete. Use 'fgets()' instead to enforce maximum bounds limits."
            })

        # scanf without width
        if SCANF_UNSAFE_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Unsafe scanf/fscanf call: '%s' format specifier without width limit",
                'recommendation': "Add width limit to string formats in scanf (e.g. '%19s' for a 20-character buffer) to prevent buffer overflows."
            })

        # strcpy
        if STRCPY_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Use of bounds-unsafe function 'strcpy()'",
                'recommendation': "Use 'strncpy()' or 'strlcpy()' and manually ensure null-termination to avoid buffer overflows."
            })

        # sprintf
        if SPRINTF_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Use of bounds-unsafe function 'sprintf()'",
                'recommendation': "Use 'snprintf()' to enforce buffer size limits."
            })

        # system()
        if SYSTEM_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Use of system() for process execution (command injection risk)",
                'recommendation': "Avoid calling system() as it spawns a subshell and is vulnerable to shell injections. Use safer system libraries (execve/posix_spawn)."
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
                'message': f"Hardcoded credential/secret assigned to variable",
                'recommendation': "Remove secrets from code. Load credentials from environment config or secure vaults."
            })

        # goto statement
        if GOTO_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'style',
                'message': "Use of 'goto' statement",
                'recommendation': "Avoid 'goto' statements as they lead to unreadable structured control flows. Refactor using loops, functions, or status variables."
            })

        # TODO / FIXME comments
        todo_match = TODO_RE.search(stripped)
        if todo_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': todo_match.start(),
                'severity': 'info',
                'category': 'style',
                'message': f"Pending checklist item comment: '{todo_match.group(1)}'",
                'recommendation': "Address and resolve the TODO/FIXME comments in this source file."
            })

        # Magic numbers in comparisons/operators
        # Match comparing with non-standard numbers, e.g., == 42 or > 999
        # Excluding 0, 1, -1, 2, 100
        magic_match = re.search(r'\b(==|!=|>|<|>=|<=|\+|-|\*|/)\s*([3-9]|[1-9]\d+)\b', stripped)
        if magic_match:
            val = int(magic_match.group(2))
            if val not in {100}:  # exclusion list
                issues.append({
                    'file': filename,
                    'line': line_no,
                    'column': magic_match.start(),
                    'severity': 'info',
                    'category': 'style',
                    'message': f"Magic number '{val}' is used directly",
                    'recommendation': "Define this number as a constant macro (e.g. '#define MAX_SIZE 42') at the top of the file."
                })

    # 5. Triple nested loops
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
                        'recommendation': "Consider optimizing nested loops."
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
                        'recommendation': "Avoid triple nested loops (O(N^3)). Refactor logic to simplify loops."
                    })
            idx += 4
            continue

        if clean_code[idx] == '}':
            current_brace_depth = clean_code[:idx].count('{') - clean_code[:idx].count('}')
            in_loop_body = [d for d in in_loop_body if d < current_brace_depth]

        idx += 1

    return issues

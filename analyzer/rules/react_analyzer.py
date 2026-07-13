import re

DANGEROUS_HTML_RE = re.compile(r'dangerouslySetInnerHTML\s*=')
LOCAL_STORAGE_SECRET_RE = re.compile(r'localStorage\.setItem\s*\(\s*[\'"`](.*(?:token|password|secret|jwt|auth).*?)[\'"`]', re.IGNORECASE)
DIRECT_DOM_RE = re.compile(r'\bdocument\.(getElementById|querySelector|querySelectorAll|getElementsByClassName|getElementsByTagName)\b')
INDEX_KEY_RE = re.compile(r'\bkey\s*=\s*\{\s*(index|i)\s*\}')
PROP_SPREAD_RE = re.compile(r'<\w+\s+[^>]*?\{\s*\.\.\.\s*\w+\s*\}')
IMG_NO_ALT_RE = re.compile(r'<img(?![^>]*\balt=)[^>]*>')
DIV_CLICK_NO_KEY_RE = re.compile(r'<div(?=[^>]*\bonClick=)(?![^>]*\bonKey(Down|Press|Up)=)[^>]*>')
INLINE_ARROW_RE = re.compile(r'\b(on[A-Z]\w+)\s*=\s*\{\s*(?:\([^)]*\)|[a-zA-Z_]\w*)\s*=>')

def check_react(code, filename):
    """
    Scans code for React-specific issues using regex patterns.
    """
    issues = []
    lines = code.splitlines()

    # 1. Multi-line checks (e.g. hooks in conditionals)
    # Match an 'if' statement block that contains a hook call
    # A simple but effective regex for hook inside if block:
    # e.g., if (...) { ... useState(...) ... }
    hooks_in_cond_re = re.compile(r'\bif\s*\(.*?\)\s*\{[^}]*?\b(use[A-Z]\w+)\s*\(', re.DOTALL)
    for match in hooks_in_cond_re.finditer(code):
        hook_name = match.group(1)
        line_no = code[:match.start()].count('\n') + 1
        issues.append({
            'file': filename,
            'line': line_no,
            'column': 0,
            'severity': 'critical',
            'category': 'react',
            'message': f"React Hook '{hook_name}' called inside conditional 'if' block",
            'recommendation': "Hooks must be called unconditionally at the top level of React function components. Move the Hook call outside of the conditional statement."
        })

    # State setter in useEffect without dependency/cleanup check
    # Let's search for useEffect containing setSomething, but not containing cleanup return
    use_effect_re = re.compile(r'useEffect\s*\(\s*(?:\(\s*\)|async\s*\(\s*\)|function\s*\(\s*\))\s*=>\s*\{([^}]*)\}', re.DOTALL)
    for match in use_effect_re.finditer(code):
        body = match.group(1)
        # Check if setting state inside useEffect
        if re.search(r'\bset[A-Z]\w+\s*\(', body):
            # Check if there is a cleanup return statement
            if 'return' not in body or not re.search(r'return\s+(?:\(\s*\)\s*=>|function)', body):
                line_no = code[:match.start()].count('\n') + 1
                issues.append({
                    'file': filename,
                    'line': line_no,
                    'column': 0,
                    'severity': 'minor',
                    'category': 'react',
                    'message': "useEffect calls state setter but lacks a cleanup function",
                    'recommendation': "Ensure state setters in useEffect either have clean dependency arrays or return a cleanup function to avoid race conditions or infinite re-render loops."
                })

    # 2. Line by line checks
    for idx, line in enumerate(lines):
        line_no = idx + 1
        stripped = line.strip()

        # Skip comment lines
        if stripped.startswith('//') or stripped.startswith('*') or stripped.startswith('/*'):
            continue

        # dangerouslySetInnerHTML
        if DANGEROUS_HTML_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'react',
                'message': "Use of 'dangerouslySetInnerHTML' attribute detected (potential XSS)",
                'recommendation': "Avoid setting HTML directly. If necessary, sanitize the inputs first using dompurify or choose standard child elements."
            })

        # localStorage secrets
        ls_match = LOCAL_STORAGE_SECRET_RE.search(stripped)
        if ls_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': ls_match.start(),
                'severity': 'major',
                'category': 'react',
                'message': f"Sensitive client storage: Saving '{ls_match.group(1)}' in localStorage",
                'recommendation': "Do not save sensitive authentication credentials or passwords in localStorage, as they are vulnerable to XSS attacks. Use secure cookies instead."
            })

        # Direct DOM manipulation
        dom_match = DIRECT_DOM_RE.search(stripped)
        if dom_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': dom_match.start(),
                'severity': 'major',
                'category': 'react',
                'message': f"Direct DOM manipulation via 'document.{dom_match.group(1)}'",
                'recommendation': "Use React refs (useRef) to interact with DOM nodes instead of bypassing the virtual DOM with raw document queries."
            })

        # Array index as key
        if INDEX_KEY_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'react',
                'message': "Using array index as React 'key' prop",
                'recommendation': "Avoid using array indices (i, index) as list keys. Use a stable, unique ID for child items to ensure correct rendering and state preservation during list updates."
            })

        # Props spreading
        if PROP_SPREAD_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'info',
                'category': 'react',
                'message': "JSX Prop spreading '{...props}' is used",
                'recommendation': "Explicitly pass required props instead of spreading. Prop spreading makes tracking props difficult and may pass unexpected HTML attributes to elements."
            })

        # Image missing alt attribute
        if IMG_NO_ALT_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'react',
                'message': "JSX <img> tag is missing an 'alt' attribute",
                'recommendation': "Always include an 'alt' attribute on <img> tags for accessibility (a11y) support. Use an empty alt='' if the image is purely decorative."
            })

        # div onClick missing keyboard handlers
        if DIV_CLICK_NO_KEY_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'react',
                'message': "Interactive <div> has onClick but lacks keyboard listeners (a11y)",
                'recommendation': "If a <div> is interactive, add keyboard event listeners (onKeyDown/onKeyPress) and a role='button' with tabIndex={0} for screen readers."
            })

        # Inline arrow function props
        arrow_match = INLINE_ARROW_RE.search(stripped)
        if arrow_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': arrow_match.start(),
                'severity': 'info',
                'category': 'react',
                'message': f"Inline arrow function assigned to JSX event handler '{arrow_match.group(1)}'",
                'recommendation': "Inline arrow functions inside render/JSX props trigger new function allocations on every render. Define event handlers as stable component methods or wrap in useCallback."
            })

        # Destructuring useState check
        # E.g., const state = useState(0) or const [val, setval] = useState(0)
        # Naming convention: [value, setValue]
        use_state_match = re.search(r'const\s+\[\s*(\w+)\s*,\s*(\w+)\s*\]\s*=\s*useState\s*\(', stripped)
        if use_state_match:
            val, setter = use_state_match.group(1), use_state_match.group(2)
            expected_setter = 'set' + val[0].upper() + val[1:]
            if setter != expected_setter:
                issues.append({
                    'file': filename,
                    'line': line_no,
                    'column': use_state_match.start(),
                    'severity': 'minor',
                    'category': 'react',
                    'message': f"useState hook destructuring naming mismatch: expected '{expected_setter}' for state '{val}'",
                    'recommendation': f"Rename setter to '{expected_setter}' to comply with React destructuring conventions and improve code legibility."
                })
        elif 'useState(' in stripped and 'const [' not in stripped:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'minor',
                'category': 'react',
                'message': "useState hook is called without array destructuring",
                'recommendation': "Destructure the return value of useState directly, e.g., 'const [state, setState] = useState(initialState)'."
            })

        # Missing key in .map()
        # Look for .map( ... => <tag without key
        map_match = re.search(r'\.map\s*\(\s*(?:\([^)]*\)|[a-zA-Z_]\w*)\s*=>\s*<(\w+)(?![^>]*\bkey=)', stripped)
        if map_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': map_match.start(),
                'severity': 'major',
                'category': 'react',
                'message': f"Returned JSX element '<{map_match.group(1)}>' in .map() loop is missing a unique 'key' prop",
                'recommendation': f"Add a unique 'key' prop to the root JSX element '<{map_match.group(1)}>' inside your map loop."
            })

    return issues

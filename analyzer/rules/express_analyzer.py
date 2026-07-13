import re

NOSQL_INJECTION_RE = re.compile(r'\.(find|findOne|update|remove|delete)\s*\(\s*req\.(body|query|params)\b')
CORS_OPEN_RE = re.compile(r'\bcors\s*\(\s*\)|origin\s*:\s*[\'"`]\*[\'"`]')
REFLECTED_INPUT_RE = re.compile(r'res\.(send|json|write|end|sendfile)\s*\(\s*req\.(body|query|params)\b')
CMD_INJECTION_RE = re.compile(r'\b(exec|execSync|spawn|spawnSync)\s*\([^)]*req\.(body|query|params)\b')
PASSWORD_IN_RESPONSE_RE = re.compile(r'res\.(send|json)\s*\(\s*\{[^}]*\bpassword\b', re.IGNORECASE)
SYNC_FS_RE = re.compile(r'\bfs\.(readFileSync|writeFileSync|existsSync|mkdirSync|rmdirSync|unlinkSync|copyFileSync)\b')
EMPTY_CATCH_RE = re.compile(r'\bcatch\s*\(\s*\w+\s*\)\s*\{\s*\}')

def check_express(code, filename):
    """
    Analyzes JavaScript code for Node/Express vulnerabilities and anti-patterns.
    """
    issues = []
    lines = code.splitlines()

    # 1. Global middleware audits (across the whole file)
    # Check for missing helmet middleware
    if 'express()' in code:
        if 'helmet(' not in code:
            issues.append({
                'file': filename,
                'line': 1,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Missing HTTP security headers middleware (helmet)",
                'recommendation': "Secure your Express app by installing and using 'helmet' middleware: app.use(helmet())."
            })
            
        # Check for missing rate limiter middleware
        if 'rateLimit(' not in code and 'limiter' not in code.lower():
            issues.append({
                'file': filename,
                'line': 1,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Missing rate limiting middleware",
                'recommendation': "Implement rate limiting (e.g. using express-rate-limit) to protect endpoints from Denial of Service (DoS) and brute-force attacks."
            })

        # Check for missing timeout configuration
        if 'timeout(' not in code and 'timeout' not in code.lower():
            issues.append({
                'file': filename,
                'line': 1,
                'column': 0,
                'severity': 'minor',
                'category': 'performance',
                'message': "No request timeout middleware configured",
                'recommendation': "Configure request timeouts (e.g. using connect-timeout) to prevent slow-loris attacks and release hanging connections."
            })

    # Check for input validation imports (Joi, Zod, express-validator)
    # If req.body is used but validation libraries are not imported
    if 'req.body' in code:
        if not re.search(r'\b(joi|zod|express-validator|yup|ajv)\b', code, re.IGNORECASE):
            issues.append({
                'file': filename,
                'line': 1,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Using 'req.body' without schema validation (e.g. Zod, Joi)",
                'recommendation': "Always validate user input schemas (using Joi, Zod, or express-validator) before processing req.body data."
            })

    # Check for async route handlers without try/catch block
    # Looks for: async (req, res ...) => { ... } and checks if it contains try/catch
    async_handler_re = re.compile(r'\basync\s*\(\s*req\s*,\s*res\s*(?:,\s*next\s*)?\)\s*=>\s*\{([^}]*)\}', re.DOTALL)
    for match in async_handler_re.finditer(code):
        body = match.group(1)
        if 'try' not in body or 'catch' not in body:
            line_no = code[:match.start()].count('\n') + 1
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Async route handler lacks try/catch block for error handling",
                'recommendation': "Wrap async handler contents in a try/catch block and call next(error) in the catch block, or use an async handler wrapper."
            })

    # Callback hell: Check if there's deep callback nesting inside express route
    # We can detect nesting of callbacks, e.g. function(err, result) { ... } inside another
    # But get_js_nesting_depth in js_analyzer already reports deep nesting globally, which covers this.

    # 2. Line by line checks
    for idx, line in enumerate(lines):
        line_no = idx + 1
        stripped = line.strip()

        # Skip comment lines
        if stripped.startswith('//') or stripped.startswith('*') or stripped.startswith('/*'):
            continue

        # NoSQL injection
        if NOSQL_INJECTION_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Potential NoSQL Injection: req.body/query used directly in MongoDB queries",
                'recommendation': "Avoid passing req.body or query parameters directly to Mongoose/MongoDB query objects. Extract specific keys or cast fields to prevent query selector injection."
            })

        # CORS open
        if CORS_OPEN_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "CORS middleware configured with wildcard '*' origin",
                'recommendation': "Restricting CORS origin access to trusted domains. Avoid using '*' wildcards in production."
            })

        # Reflecting user input
        if REFLECTED_INPUT_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'security',
                'message': "Unsanitized user input reflected directly in response (potential XSS)",
                'recommendation': "Sanitize or escape variables from req.body/query before outputting them back in responses."
            })

        # Command injection
        if CMD_INJECTION_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Potential Command Injection: executing process using user input variables",
                'recommendation': "Avoid executing shell commands using child_process.exec() with variables derived from req. If necessary, strictly validate and sanitize the input or use spawn with argument arrays."
            })

        # Password in response
        if PASSWORD_IN_RESPONSE_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "API response contains unhashed or hardcoded password fields",
                'recommendation': "Filter out sensitive user properties (such as password, token, pin) before serializing responses."
            })

        # Synchronous file operations
        sync_match = SYNC_FS_RE.search(stripped)
        if sync_match:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': sync_match.start(),
                'severity': 'major',
                'category': 'performance',
                'message': f"Synchronous file operation 'fs.{sync_match.group(1)}()' in web server path",
                'recommendation': "Synchronous operations block the single-threaded Node.js event loop. Use async file system methods (fs.promises or callbacks) instead."
            })

        # Empty catch blocks
        if EMPTY_CATCH_RE.search(stripped):
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'major',
                'category': 'logic',
                'message': "Empty catch block: errors are swallowed silently",
                'recommendation': "Handle the caught error appropriately (e.g. logging it, responding to the client, or calling next(error) in Express)."
            })

        # eval with req input
        if 'eval(' in stripped and 'req.' in stripped:
            issues.append({
                'file': filename,
                'line': line_no,
                'column': 0,
                'severity': 'critical',
                'category': 'security',
                'message': "Potential Remote Code Execution: eval() invoked with user-controlled input",
                'recommendation': "Never call eval() with any inputs that originate from the client request."
            })

    return issues

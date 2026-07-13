import os
from analyzer.rules import (
    detect_language, check_syntax, check_errors, check_complexity,
    check_style, check_security, check_performance,
    check_js, check_react, check_express, check_java, check_c, check_generic
)
from analyzer.ml_model import PRReviewerMLModel
from analyzer.scoring import calculate_score

# Singleton ML model instance to avoid re-reading pickle files on every file
ml_model = PRReviewerMLModel()

def analyze_file(code, filename):
    """
    Orchestrates the static analysis of a single code file.
    Runs rules, optionally runs ML, deduplicates results, and scores the file.
    """
    lang = detect_language(filename)
    issues = []
    
    # If no language detected, treat as generic
    if not lang:
        issues.extend(check_generic(code, filename))
    elif lang == 'python':
        # 1. Syntax check
        syntax_issues = check_syntax(code, filename)
        if syntax_issues:
            # If there is a syntax error, we cannot run AST rules or ML.
            issues.extend(syntax_issues)
        else:
            # 2. Run Python AST rules
            issues.extend(check_errors(code, filename))
            issues.extend(check_complexity(code, filename))
            issues.extend(check_style(code, filename))
            issues.extend(check_security(code, filename))
            issues.extend(check_performance(code, filename))
            
            # 3. Run ML model predictions (Python only)
            if ml_model.available:
                ml_res = ml_model.review(code, filename)
                if ml_res['issues']:
                    issues.extend(ml_res['issues'])
    elif lang in ('javascript', 'typescript'):
        # 1. Run core JavaScript rules
        issues.extend(check_js(code, filename))
        
        # 2. React Auto-detection: check extension or patterns
        is_react = False
        _, ext = os.path.splitext(filename.lower())
        if ext in ('.jsx', '.tsx'):
            is_react = True
        elif 'import react' in code.lower() or 'usestate' in code.lower() or 'useeffect' in code.lower():
            is_react = True
        elif re_contains_jsx(code):
            is_react = True
            
        if is_react:
            issues.extend(check_react(code, filename))
            
        # 3. Express Auto-detection: check patterns
        is_express = False
        if "require('express')" in code or 'import express' in code or 'app.get(' in code or 'req.body' in code or 'res.json' in code:
            is_express = True
            
        if is_express:
            issues.extend(check_express(code, filename))
    elif lang == 'java':
        issues.extend(check_java(code, filename))
    elif lang in ('c', 'cpp'):
        issues.extend(check_c(code, filename))
    else:
        # Fallback generic analyzer for other languages (Go, Ruby, PHP, C#)
        issues.extend(check_generic(code, filename))

    # Deduplicate issues
    # Key: (line, category, first 30 characters of message)
    # Keeping the first occurrence. Since rules are appended first and ML issues later,
    # rule-based findings are preferred over ML-based findings.
    deduped_issues = []
    seen_keys = set()
    
    for issue in issues:
        line = issue.get('line', 1)
        category = issue.get('category', 'general')
        msg = issue.get('message', '')
        msg_sig = msg[:30].lower()
        
        key = (line, category, msg_sig)
        if key not in seen_keys:
            seen_keys.add(key)
            deduped_issues.append(issue)

    # Calculate scores
    scoring_res = calculate_score(deduped_issues)
    
    return {
        'file': filename,
        'score': scoring_res['score'],
        'grade': scoring_res['grade'],
        'critical_count': scoring_res['critical_count'],
        'major_count': scoring_res['major_count'],
        'minor_count': scoring_res['minor_count'],
        'info_count': scoring_res['info_count'],
        'total_issues': scoring_res['total_issues'],
        'issues': deduped_issues
    }

def re_contains_jsx(code):
    """Simple check for JSX patterns like <Component /> or <div>"""
    import re
    # Look for JSX tags (starts with < followed by letter, ends with > or />)
    return bool(re.search(r'<\s*[a-zA-Z][^>]*?/?>', code))

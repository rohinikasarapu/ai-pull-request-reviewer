import os
import subprocess
from analyzer.engine import analyze_file
from analyzer.project_scanner import combine_results
from analyzer.report_generator import generate_markdown, generate_html

SUPPORTED_EXTENSIONS = {'.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.c', '.h', '.go', '.rb', '.php', '.cs'}

def get_changed_files():
    """Runs git diff to find files changed between origin/main and HEAD."""
    try:
        # Fetch origin main to ensure diff can compare
        subprocess.run(['git', 'fetch', 'origin', 'main:main'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        result = subprocess.run(
            ['git', 'diff', '--name-only', 'origin/main...HEAD'],
            capture_output=True, text=True, check=True
        )
        files = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        return files
    except Exception as e:
        print(f"Error getting changed files from git diff: {e}")
        # Fallback to local git diff
        try:
            result = subprocess.run(
                ['git', 'diff', '--name-only', 'main...HEAD'],
                capture_output=True, text=True, check=True
            )
            return [line.strip() for line in result.stdout.splitlines() if line.strip()]
        except Exception:
            return []

def run_ci_review():
    print("Gathering list of changed files in this PR...")
    changed_files = get_changed_files()
    
    # Filter to supported extensions
    files_to_review = []
    for f in changed_files:
        if os.path.exists(f) and os.path.isfile(f):
            _, ext = os.path.splitext(f.lower())
            if ext in SUPPORTED_EXTENSIONS:
                files_to_review.append(f)
                
    if not files_to_review:
        print("No supported code files changed in this PR. Skipping review.")
        with open('review_comment.md', 'w') as comment_file:
            comment_file.write("# PR AI Code Review\nNo supported source code files were modified in this pull request.")
        return

    print(f"Analyzing {len(files_to_review)} modified files...")
    file_results = []
    
    for filename in files_to_review:
        try:
            with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            res = analyze_file(content, filename)
            file_results.append(res)
            print(f" - {filename}: Score {res['score']}")
        except Exception as e:
            print(f"Error reviewing {filename}: {e}")

    # Combine file results
    combined = combine_results(file_results)
    print(f"\nOverall Quality Score: {combined['score']} ({combined['grade']})")

    # Generate full reports
    generate_markdown(combined, 'review_report.md')
    generate_html(combined, 'review_report.html')
    print("Full report saves to review_report.md and review_report.html")

    # Generate concise comment markdown (limit list to 15 critical/major issues)
    comment = []
    comment.append("## 🤖 Pull Request AI Code Review Summary")
    comment.append(f"### Score: **{combined['score']}/100** (Grade **{combined['grade']}**)")
    comment.append("| Severity | Count |")
    comment.append("| :--- | :---: |")
    comment.append(f"| 🔴 Critical | {combined.get('critical_count', 0)} |")
    comment.append(f"| 🟠 Major | {combined.get('major_count', 0)} |")
    comment.append(f"| 🟡 Minor | {combined.get('minor_count', 0)} |")
    comment.append(f"| 🔵 Info | {combined.get('info_count', 0)} |\n")

    issues = combined.get('issues', [])
    # Filter critical/major issues
    priority_issues = [i for i in issues if i.get('severity', '').lower() in ('critical', 'major')]
    
    if priority_issues:
        comment.append("### ⚠️ Key Findings (Top Critical & Major Issues)")
        comment.append("| File | Line | Severity | Category | Message |")
        comment.append("| :--- | :---: | :---: | :---: | :--- |")
        
        # Limit to 15
        for issue in priority_issues[:15]:
            filename = issue.get('file', '')
            line = issue.get('line', 1)
            severity = "🔴 CRIT" if issue.get('severity', '').lower() == 'critical' else " 🟠 MAJ"
            category = issue.get('category', '')
            msg = issue.get('message', '')
            comment.append(f"| `{filename}` | {line} | {severity} | {category} | {msg} |")
            
        if len(priority_issues) > 15:
            comment.append(f"\n*(Truncated {len(priority_issues) - 15} other critical/major findings. Download the full artifacts to view them all.)*")
    else:
        comment.append("✨ **All checks passed!** No critical or major issues found in changed files.")

    comment.append("\n---\n*Report generated automatically by PR AI Code Reviewer. Download runner artifacts for full code quality breakdowns.*")

    with open('review_comment.md', 'w', encoding='utf-8') as f:
        f.write('\n'.join(comment))
    print("Concise PR comment saved to review_comment.md")

if __name__ == '__main__':
    run_ci_review()

import os
import sys
import json
import requests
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

def post_github_comment(repo, pr_number, token, body_content):
    """Posts a comment on the GitHub PR using the REST API."""
    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    headers = {
        'Accept': 'application/vnd.github.v3+json',
        'Authorization': f'token {token}',
        'User-Agent': 'PR-AI-Reviewer-Action'
    }
    try:
        res = requests.post(url, headers=headers, json={'body': body_content})
        if res.status_code == 201:
            print("Successfully posted review comment on GitHub PR.")
        else:
            print(f"Failed to post GitHub comment: {res.status_code} - {res.text}")
    except Exception as e:
        print(f"Error posting GitHub comment: {e}")

def set_action_outputs(score, grade, total_issues, critical_count):
    """Sets GITHUB_OUTPUT environment variables for downstream actions."""
    output_file = os.environ.get('GITHUB_OUTPUT')
    if output_file:
        try:
            with open(output_file, 'a') as f:
                f.write(f"score={score}\n")
                f.write(f"grade={grade}\n")
                f.write(f"total-issues={total_issues}\n")
                f.write(f"critical-count={critical_count}\n")
            print("GitHub Action output variables set successfully.")
        except Exception as e:
            print(f"Failed to write GITHUB_OUTPUT: {e}")
    else:
        print("GITHUB_OUTPUT environment variable not set. Skipping.")

def run():
    # 1. Analyze files
    changed_files = get_changed_files()
    files_to_review = []
    for f in changed_files:
        if os.path.exists(f) and os.path.isfile(f):
            _, ext = os.path.splitext(f.lower())
            if ext in SUPPORTED_EXTENSIONS:
                files_to_review.append(f)
                
    if not files_to_review:
        print("No supported code files changed in this PR. Skipping review.")
        set_action_outputs(100.0, 'A', 0, 0)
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

    # Combine results
    combined = combine_results(file_results)
    score = combined['score']
    grade = combined['grade']
    total_issues = combined.get('total_issues', 0)
    critical_count = combined.get('critical_count', 0)
    major_count = combined.get('major_count', 0)

    print(f"\nOverall Quality Score: {score} ({grade})")

    # Generate full reports
    generate_markdown(combined, 'review_report.md')
    generate_html(combined, 'review_report.html')

    # Post GitHub comment if requested
    post_comment_env = os.environ.get('POST_COMMENT', 'true').lower() == 'true'
    repo = os.environ.get('GITHUB_REPOSITORY')
    token = os.environ.get('GITHUB_TOKEN')
    event_path = os.environ.get('GITHUB_EVENT_PATH')
    
    pr_number = None
    if event_path and os.path.exists(event_path):
        try:
            with open(event_path, 'r') as f:
                event_data = json.load(f)
            pr_number = event_data.get('pull_request', {}).get('number')
        except Exception as e:
            print(f"Failed to read GITHUB_EVENT_PATH: {e}")

    # Format review comment
    comment = []
    comment.append("## 🤖 Pull Request AI Code Review Summary")
    comment.append(f"### Score: **{score}/100** (Grade **{grade}**)")
    comment.append("| Severity | Count |")
    comment.append("| :--- | :---: |")
    comment.append(f"| 🔴 Critical | {critical_count} |")
    comment.append(f"| 🟠 Major | {major_count} |")
    comment.append(f"| 🟡 Minor | {combined.get('minor_count', 0)} |")
    comment.append(f"| 🔵 Info | {combined.get('info_count', 0)} |\n")

    issues = combined.get('issues', [])
    priority_issues = [i for i in issues if i.get('severity', '').lower() in ('critical', 'major')]
    
    if priority_issues:
        comment.append("### ⚠️ Key Findings (Top Critical & Major Issues)")
        comment.append("| File | Line | Severity | Category | Message |")
        comment.append("| :--- | :---: | :---: | :---: | :--- |")
        for issue in priority_issues[:15]:
            filename = issue.get('file', '')
            line = issue.get('line', 1)
            severity = "🔴 CRIT" if issue.get('severity', '').lower() == 'critical' else "🟠 MAJ"
            category = issue.get('category', '')
            msg = issue.get('message', '')
            comment.append(f"| `{filename}` | {line} | {severity} | {category} | {msg} |")
            
        if len(priority_issues) > 15:
            comment.append(f"\n*(Truncated {len(priority_issues) - 15} other critical/major findings. Download the artifacts to view them all.)*")
    else:
        comment.append("✨ **All checks passed!** No critical or major issues found in changed files.")

    comment.append("\n---\n*Report generated automatically by PR AI Code Reviewer.*")
    comment_body = '\n'.join(comment)

    # Post comment if PR context is fully available
    if post_comment_env and repo and pr_number and token:
        post_github_comment(repo, pr_number, token, comment_body)
    else:
        print("PR details or tokens not fully configured in Action environment. Writing locally to review_comment.md instead.")
        with open('review_comment.md', 'w', encoding='utf-8') as f:
            f.write(comment_body)

    # Set Outputs
    set_action_outputs(score, grade, total_issues, critical_count)

    # Enforce quality gates
    fail_on_critical = os.environ.get('FAIL_ON_CRITICAL', 'false').lower() == 'true'
    min_score = float(os.environ.get('MIN_SCORE', '0'))

    if fail_on_critical and critical_count > 0:
        print(f"\n❌ Fail Gate: PR has {critical_count} critical issues and FAIL_ON_CRITICAL is active.")
        sys.exit(1)
        
    if score < min_score:
        print(f"\n❌ Fail Gate: Score {score} is below the required minimum score of {min_score}.")
        sys.exit(1)

    print("\n✅ PR review completed successfully. All quality gates passed.")

if __name__ == '__main__':
    run()

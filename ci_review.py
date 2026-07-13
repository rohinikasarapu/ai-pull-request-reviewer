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
            res['filename'] = filename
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
        # ---------------- Generate Professional PR Comment ---------------- #

    comment = []

    comment.append("# 🤖 AI Pull Request Review")
    comment.append("")
    comment.append("> Thank you for your contribution! This pull request has been automatically analyzed by the **AI Pull Request Reviewer**.")
    comment.append("")
    comment.append("The review includes **Static Analysis, Security Checks, Code Quality, Maintainability, Performance, and Best Practices**.")
    comment.append("")

    # Dashboard
    comment.append("## 📊 Review Dashboard")
    comment.append("")
    comment.append(
        f"This review analyzed **{len(file_results)}** file(s) and detected "
        f"**{combined.get('critical_count',0)} Critical**, "
        f"**{combined.get('major_count',0)} Major**, "
        f"**{combined.get('minor_count',0)} Minor** issue(s)."
    )
    comment.append("")
    comment.append(f"**Overall Quality Score:** `{combined['score']}/100`")
    comment.append(f"**Grade:** **{combined['grade']}**")
    comment.append(f"**Files Reviewed:** `{len(file_results)}`")
    comment.append("")

    comment.append("| Severity | Count |")
    comment.append("|----------|------:|")
    comment.append(f"| 🔴 Critical | **{combined.get('critical_count',0)}** |")
    comment.append(f"| 🟠 Major | **{combined.get('major_count',0)}** |")
    comment.append(f"| 🟡 Minor | **{combined.get('minor_count',0)}** |")
    comment.append(f"| 🔵 Info | **{combined.get('info_count',0)}** |")
    comment.append("")
    recommendations = {
        "syntax": "Fix the syntax error and ensure the file compiles successfully.",
        "security": "Resolve the security vulnerability before merging.",
        "performance": "Optimize the implementation to improve runtime performance.",
        "style": "Follow the project's coding standards and naming conventions.",
        "complexity": "Refactor the code to reduce complexity and improve readability.",
        "error": "Handle the error using proper exception handling.",
    }

    impact_map = {
        "syntax": "The application may fail to compile or execute.",
        "security": "Sensitive information or application security may be compromised.",
        "performance": "The application may consume more resources or respond slowly.",
        "complexity": "Future maintenance and debugging become more difficult.",
        "style": "Code readability and maintainability are reduced.",
    }
    issues = combined.get("issues", [])

    priority = [
        i for i in issues
        if i.get("severity","").lower() in ("critical","major")
    ]

    if priority:

        comment.append("## 🚨 High Priority Findings")
        comment.append("")

        for index, issue in enumerate(priority[:15], start=1):

            severity = "🔴 Critical" if issue["severity"].lower()=="critical" else "🟠 Major"

            comment.append(f"### {index}. {severity}")
            comment.append("")
            comment.append(f"**📄 File:** `{issue.get('file','Unknown')}`")
            comment.append(f"**📍 Line:** {issue.get('line',1)}")
            comment.append(f"**🏷 Category:** {issue.get('category','General')}")
            comment.append("")
            comment.append("**Issue**")
            comment.append(issue.get("message","No description available"))
            comment.append("")
            comment.append("**Impact**")
            category = issue.get("category", "").lower()
            comment.append(issue.get(
                "impact",
                impact_map.get(
                    category,
                    "This issue may negatively affect code quality."
                )
            ))
            comment.append("")
            comment.append("**Recommendation**")
            comment.append(
                issue.get(
                    "recommendation",
                    recommendations.get(
                        category,
                        "Review and resolve this issue before merging."
                    )
                )
            )
            comment.append("")
            comment.append("---")

    else:

        comment.append("## ✅ Code Quality Status")
        comment.append("")
        comment.append("No **Critical** or **Major** issues were detected.")
        comment.append("The submitted changes satisfy the primary quality checks.")
        comment.append("")

    comment.append("## 📂 Files Reviewed")
    comment.append("")

    for file in file_results:
        comment.append(f"- `{file['filename']}` — **{file['score']}/100**")

    comment.append("")

    comment.append("## 💡 Recommendations")
    comment.append("")

    if combined.get("critical_count",0):
        comment.append("1. Resolve all **Critical** issues before merging.")

    if combined.get("major_count",0):
        comment.append("2. Address **Major** issues to improve reliability and maintainability.")

    if combined.get("minor_count",0):
        comment.append("3. Review **Minor** findings to improve readability and coding standards.")

    if (
        combined.get("critical_count",0)==0 and
        combined.get("major_count",0)==0
    ):
        comment.append("✅ The pull request is in good condition. Minor improvements can be addressed later.")

    comment.append("")

    comment.append("## 🚀 Merge Recommendation")
    comment.append("")

    if combined["score"] >= 90:
        comment.append("🟢 **Ready for Merge**")

    elif combined["score"] >= 75:
        comment.append("🟡 **Merge after recommended improvements**")

    elif combined["score"] >= 60:
        comment.append("🟠 **Changes Required before Merge**")

    else:
        comment.append("🔴 **Merge is NOT recommended until all critical issues are resolved.**")

    comment.append("")
    comment.append("---")
    comment.append("## 📎 Generated Reports")
    comment.append("")
    comment.append("- 📄 review_report.md")
    comment.append("- 🌐 review_report.html")
    comment.append("")
    comment.append("---")
    comment.append("🤖 **AI Pull Request Reviewer**")
    comment.append("")
    comment.append("*Generated automatically using Static Analysis, Rule Engine, Security Scanner, Maintainability Metrics, Performance Analysis, and AI-assisted Code Quality Assessment.*")

    with open("review_comment.md","w",encoding="utf-8") as f:
        f.write("\n".join(comment))

    print("Professional PR review comment generated successfully.")

if __name__ == '__main__':
    run_ci_review()

import json
import os

def generate_markdown(results, output_path, pr_info=None):
    """Generates a clean Markdown report with summaries, breakdowns, and issues."""
    md = []
    md.append("# Pull Request Code Quality Review Report\n")
    
    if pr_info:
        md.append("## Pull Request Details")
        md.append(f"- **Title:** {pr_info.get('title', 'N/A')}")
        md.append(f"- **Author:** {pr_info.get('author', 'N/A')}")
        md.append(f"- **Target Branch:** {pr_info.get('branch', 'N/A')}")
        md.append(f"- **Stats:** +{pr_info.get('additions', 0)} / -{pr_info.get('deletions', 0)} lines changed\n")
        
    # Score Card
    score = results.get('score', 100)
    grade = results.get('grade', 'A')
    md.append("## Summary Score")
    md.append("| Metric | Value |")
    md.append("| :--- | :--- |")
    md.append(f"| **Overall Score** | **{score} / 100** |")
    md.append(f"| **Letter Grade** | **{grade}** |")
    md.append(f"| **Critical Issues** | {results.get('critical_count', 0)} |")
    md.append(f"| **Major Issues** | {results.get('major_count', 0)} |")
    md.append(f"| **Minor Issues** | {results.get('minor_count', 0)} |")
    md.append(f"| **Info Notes** | {results.get('info_count', 0)} |\n")
    
    # File Breakdown (if multiple files)
    breakdown = results.get('file_breakdown', [])
    if breakdown:
        md.append("## File Breakdown")
        md.append("| File Path | Score | Grade | Critical | Major | Minor | Info | Total |")
        md.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for f in breakdown:
            md.append(f"| {f['file']} | {f['score']} | {f['grade']} | {f['critical']} | {f['major']} | {f['minor']} | {f['info']} | {f['total_issues']} |")
        md.append("\n")

    # Detailed Findings
    issues = results.get('issues', [])
    md.append("## Detailed Findings")
    if not issues:
        md.append("🎉 No issues detected! Excellent work! Codebase meets all quality rules.\n")
    else:
        # Group issues by severity
        severities = ['critical', 'major', 'minor', 'info']
        for sev in severities:
            sev_issues = [i for i in issues if i.get('severity', '').lower() == sev]
            if not sev_issues:
                continue
                
            md.append(f"### {sev.upper()} FINDINGS")
            md.append("| File | Line | Category | Message | Recommendation |")
            md.append("| :--- | :---: | :---: | :--- | :--- |")
            for issue in sev_issues:
                file_link = f"`{issue.get('file', 'N/A')}`"
                line = issue.get('line', 1)
                cat = issue.get('category', 'general')
                msg = issue.get('message', '')
                rec = issue.get('recommendation', '')
                # Ensure newlines in markdown cell content don't break the table
                msg = msg.replace('\n', '<br>')
                rec = rec.replace('\n', '<br>')
                md.append(f"| {file_link} | {line} | {cat} | {msg} | {rec} |")
            md.append("\n")

        # Recommendations Checklist
        md.append("## Action Checklist")
        for idx, issue in enumerate(issues):
            sev = issue.get('severity', '').upper()
            msg = issue.get('message', '')
            filename = issue.get('file', '')
            line = issue.get('line', 1)
            md.append(f"- [ ] **[{sev}]** {filename}:{line} - {msg}")
        md.append("\n")

    # Save to file
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))

def generate_html(results, output_path, pr_info=None):
    """Generates a premium dark-themed HTML code review dashboard."""
    score = results.get('score', 100)
    grade = results.get('grade', 'A')
    
    # Map grade to color theme
    color_map = {
        'A': '#4caf50', # Green
        'B': '#8bc34a', # Light Green
        'C': '#ffc107', # Amber
        'D': '#ff9800', # Orange
        'F': '#f44336'  # Red
    }
    grade_color = color_map.get(grade, '#667eea')
    
    pr_details_html = ""
    if pr_info:
        pr_details_html = f"""
        <div class="pr-info-box">
            <h3>Pull Request Details</h3>
            <div class="pr-grid">
                <div><strong>PR Title:</strong> {pr_info.get('title', 'N/A')}</div>
                <div><strong>Author:</strong> {pr_info.get('author', 'N/A')}</div>
                <div><strong>Branch:</strong> {pr_info.get('branch', 'N/A')}</div>
                <div><strong>Stats:</strong> <span class="additions">+{pr_info.get('additions', 0)}</span> / <span class="deletions">-{pr_info.get('deletions', 0)}</span> lines</div>
            </div>
        </div>
        """

    # Build File Breakdown Rows
    breakdown_rows = ""
    for f in results.get('file_breakdown', []):
        breakdown_rows += f"""
        <tr>
            <td>{f['file']}</td>
            <td><span class="badge score-badge" style="background: {color_map.get(f['grade'], '#1a1a2e')}">{f['score']}</span></td>
            <td><strong>{f['grade']}</strong></td>
            <td><span class="count crit">{f['critical']}</span></td>
            <td><span class="count maj">{f['major']}</span></td>
            <td><span class="count min">{f['minor']}</span></td>
            <td><span class="count inf">{f['info']}</span></td>
            <td>{f['total_issues']}</td>
        </tr>
        """
        
    # Build Detailed Issues
    issues_html = ""
    issues = results.get('issues', [])
    if not issues:
        issues_html = """
        <div class="no-issues-card">
            <span class="success-icon">🎉</span>
            <h3>No issues found!</h3>
            <p>Your code is extremely clean and compliant with all analyzer standards.</p>
        </div>
        """
    else:
        # Sort issues: Critical, Major, Minor, Info
        severity_order = {'critical': 0, 'major': 1, 'minor': 2, 'info': 3}
        sorted_issues = sorted(issues, key=lambda x: severity_order.get(x.get('severity', '').lower(), 99))
        
        for idx, issue in enumerate(sorted_issues):
            sev = issue.get('severity', 'info').lower()
            confidence_tag = ""
            if issue.get('source') == 'ml_model':
                conf = int(issue.get('confidence', 0.5) * 100)
                confidence_tag = f'<span class="badge ml-tag">ML Model ({conf}% confidence)</span>'
            else:
                confidence_tag = '<span class="badge rule-tag">Deterministic Rule</span>'

            issues_html += f"""
            <div class="issue-card {sev}">
                <div class="issue-header">
                    <span class="badge sev-badge {sev}">{sev.upper()}</span>
                    <span class="issue-title">File: <code>{issue.get('file', 'N/A')}</code> (Line {issue.get('line', 1)})</span>
                    {confidence_tag}
                </div>
                <div class="issue-meta">
                    <strong>Category:</strong> <span class="category-name">{issue.get('category', 'general')}</span>
                </div>
                <div class="issue-body">
                    <p class="issue-msg">{issue.get('message', '')}</p>
                    <div class="recommendation-block">
                        <strong>Recommendation:</strong>
                        <p>{issue.get('recommendation', '')}</p>
                    </div>
                </div>
            </div>
            """

    # HTML Template
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Pull Request Code Quality Report</title>
    <style>
        :root {{
            --bg-color: #0f0f23;
            --card-bg: #1a1a2e;
            --border-color: #2a2a4a;
            --text-color: #e0e0e0;
            --text-muted: #8e8ea8;
            --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            --critical-color: #f44336;
            --major-color: #ff9800;
            --minor-color: #ffc107;
            --info-color: #00bcd4;
        }}
        
        body {{
            background-color: var(--bg-color);
            color: var(--text-color);
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 0;
            line-height: 1.6;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 20px;
        }}
        
        header {{
            text-align: center;
            margin-bottom: 40px;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border-color);
        }}
        
        h1 {{
            margin: 0;
            font-size: 2.5rem;
            background: var(--primary-gradient);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        
        .dashboard-grid {{
            display: grid;
            grid-template-columns: 1fr 2fr;
            gap: 30px;
            margin-bottom: 40px;
        }}
        
        @media (max-width: 768px) {{
            .dashboard-grid {{
                grid-template-columns: 1fr;
            }}
        }}
        
        .card {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 25px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }}
        
        .score-circle-container {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
        }}
        
        .score-circle {{
            width: 150px;
            height: 150px;
            border-radius: 50%;
            border: 8px solid var(--border-color);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 2.8rem;
            font-weight: bold;
            margin-bottom: 15px;
        }}
        
        .grade-badge {{
            font-size: 1.8rem;
            padding: 5px 25px;
            border-radius: 20px;
            color: #fff;
            font-weight: bold;
            display: inline-block;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
            text-align: center;
            margin-top: 20px;
        }}
        
        .stat-box {{
            padding: 15px 5px;
            border-radius: 8px;
            border: 1px solid var(--border-color);
        }}
        
        .stat-box.crit {{ border-left: 4px solid var(--critical-color); }}
        .stat-box.maj {{ border-left: 4px solid var(--major-color); }}
        .stat-box.min {{ border-left: 4px solid var(--minor-color); }}
        .stat-box.inf {{ border-left: 4px solid var(--info-color); }}
        
        .stat-val {{
            font-size: 1.8rem;
            font-weight: bold;
            display: block;
        }}
        
        .stat-lbl {{
            font-size: 0.8rem;
            color: var(--text-muted);
            text-transform: uppercase;
        }}
        
        .pr-info-box {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 30px;
        }}
        
        .pr-info-box h3 {{ margin-top: 0; }}
        
        .pr-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }}
        
        .additions {{ color: #4caf50; font-weight: bold; }}
        .deletions {{ color: #f44336; font-weight: bold; }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        
        th, td {{
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }}
        
        th {{
            background-color: rgba(255,255,255,0.03);
            font-weight: bold;
        }}
        
        tr:hover td {{
            background-color: rgba(255,255,255,0.01);
        }}
        
        .badge {{
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.8rem;
            font-weight: bold;
        }}
        
        .sev-badge.critical {{ background-color: var(--critical-color); color: #fff; }}
        .sev-badge.major {{ background-color: var(--major-color); color: #fff; }}
        .sev-badge.minor {{ background-color: var(--minor-color); color: #1a1a2e; }}
        .sev-badge.info {{ background-color: var(--info-color); color: #fff; }}
        
        .ml-tag {{ background-color: #764ba2; color: #fff; }}
        .rule-tag {{ background-color: #2e3b5e; color: #fff; }}
        
        .count {{
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 0.85rem;
            font-weight: bold;
        }}
        .count.crit {{ background-color: rgba(244, 67, 54, 0.2); color: var(--critical-color); }}
        .count.maj {{ background-color: rgba(255, 152, 0, 0.2); color: var(--major-color); }}
        .count.min {{ background-color: rgba(255, 193, 7, 0.2); color: var(--minor-color); }}
        .count.inf {{ background-color: rgba(0, 188, 212, 0.2); color: var(--info-color); }}
        
        .issue-card {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            border-left: 5px solid var(--border-color);
        }}
        
        .issue-card.critical {{ border-left-color: var(--critical-color); }}
        .issue-card.major {{ border-left-color: var(--major-color); }}
        .issue-card.minor {{ border-left-color: var(--minor-color); }}
        .issue-card.info {{ border-left-color: var(--info-color); }}
        
        .issue-header {{
            display: flex;
            align-items: center;
            gap: 15px;
            flex-wrap: wrap;
            margin-bottom: 10px;
        }}
        
        .issue-title {{
            font-size: 1.1rem;
            font-weight: bold;
        }}
        
        .issue-meta {{
            font-size: 0.9rem;
            color: var(--text-muted);
            margin-bottom: 15px;
        }}
        
        .recommendation-block {{
            background-color: rgba(255,255,255,0.02);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 15px;
            margin-top: 15px;
        }}
        
        .recommendation-block strong {{
            color: #4caf50;
            display: block;
            margin-bottom: 5px;
        }}
        
        .recommendation-block p {{
            margin: 0;
        }}
        
        .no-issues-card {{
            text-align: center;
            padding: 40px;
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
        }}
        
        .success-icon {{
            font-size: 3rem;
            display: block;
            margin-bottom: 15px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Pull Request Code Quality Review</h1>
            <p style="color: var(--text-muted)">Automated Rule-Based & ML-Powered Source Code Review Dashboard</p>
        </header>
        
        {pr_details_html}
        
        <div class="dashboard-grid">
            <!-- Score overview -->
            <div class="card score-circle-container">
                <h3>Quality Grade</h3>
                <div class="score-circle" style="border-color: {grade_color}; color: {grade_color}">
                    {score}
                </div>
                <div class="grade-badge" style="background-color: {grade_color}">
                    Grade {grade}
                </div>
            </div>
            
            <!-- Issues overview -->
            <div class="card">
                <h3>Issue Summary</h3>
                <p style="color: var(--text-muted); margin-bottom: 30px;">Weighted penalty deduction is applied based on issue severity levels.</p>
                <div class="stats-grid">
                    <div class="stat-box crit">
                        <span class="stat-val" style="color: var(--critical-color)">{results.get('critical_count', 0)}</span>
                        <span class="stat-lbl">Critical</span>
                    </div>
                    <div class="stat-box maj">
                        <span class="stat-val" style="color: var(--major-color)">{results.get('major_count', 0)}</span>
                        <span class="stat-lbl">Major</span>
                    </div>
                    <div class="stat-box min">
                        <span class="stat-val" style="color: var(--minor-color)">{results.get('minor_count', 0)}</span>
                        <span class="stat-lbl">Minor</span>
                    </div>
                    <div class="stat-box inf">
                        <span class="stat-val" style="color: var(--info-color)">{results.get('info_count', 0)}</span>
                        <span class="stat-lbl">Info</span>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- File Breakdown table -->
        {f'<div class="card" style="margin-bottom: 40px;"><h3>File Breakdown</h3><div style="overflow-x: auto;"><table><thead><tr><th>File Path</th><th>Score</th><th>Grade</th><th>Critical</th><th>Major</th><th>Minor</th><th>Info</th><th>Total Issues</th></tr></thead><tbody>{breakdown_rows}</tbody></table></div></div>' if results.get('file_breakdown') else ''}
        
        <!-- Detailed Issues List -->
        <h2>Detailed Findings List</h2>
        <div class="issues-list">
            {issues_html}
        </div>
    </div>
</body>
</html>
"""
    
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

def generate_json(results, output_path, pr_info=None):
    """Generates a structured JSON review report."""
    report_data = {
        'pr_info': pr_info,
        'metrics': {
            'score': results.get('score', 100),
            'grade': results.get('grade', 'A'),
            'critical_count': results.get('critical_count', 0),
            'major_count': results.get('major_count', 0),
            'minor_count': results.get('minor_count', 0),
            'info_count': results.get('info_count', 0),
            'total_issues': results.get('total_issues', 0)
        },
        'file_breakdown': results.get('file_breakdown', []),
        'issues': results.get('issues', [])
    }
    
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=2)

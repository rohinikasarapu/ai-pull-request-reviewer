import os
import subprocess
import shutil
from analyzer.rules.language_detector import detect_language
from analyzer.scoring import calculate_score

SKIPPED_DIRS = {'node_modules', '.git', '__pycache__', '.venv', 'dist', 'build', 'venv', 'env'}
SUPPORTED_EXTENSIONS = {'.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.c', '.h', '.go', '.rb', '.php', '.cs'}

def scan_directory(dir_path, analyze_file_fn):
    """
    Walks directory, skips ignored folders, reads supported files,
    and analyzes them using the provided analyze_file_fn.
    """
    file_results = []
    
    for root, dirs, files in os.walk(dir_path):
        # Prune ignored directories in-place to prevent os.walk from entering them
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS]
        
        for file in files:
            _, ext = os.path.splitext(file.lower())
            if ext in SUPPORTED_EXTENSIONS:
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, dir_path).replace('\\', '/')
                
                try:
                    with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                        code = f.read()
                    
                    # Analyze code file
                    result = analyze_file_fn(code, rel_path)
                    file_results.append(result)
                except Exception as e:
                    # In case of file reading error, log it as an issue
                    file_results.append({
                        'file': rel_path,
                        'score': 0.0,
                        'grade': 'F',
                        'critical_count': 1,
                        'major_count': 0,
                        'minor_count': 0,
                        'info_count': 0,
                        'total_issues': 1,
                        'issues': [{
                            'file': rel_path,
                            'line': 1,
                            'column': 0,
                            'severity': 'critical',
                            'category': 'logic',
                            'message': f"Failed to read file: {str(e)}",
                            'recommendation': "Ensure file is UTF-8 encoded and not corrupted."
                        }]
                    })
                    
    return combine_results(file_results)

def combine_results(file_results):
    """
    Combines individual file analysis results into a single report.
    Averages scores, merges issues, and builds a file breakdown table.
    """
    if not file_results:
        return {
            'score': 100.0,
            'grade': 'A',
            'critical_count': 0,
            'major_count': 0,
            'minor_count': 0,
            'info_count': 0,
            'total_issues': 0,
            'issues': [],
            'file_breakdown': [],
            'is_multi_file': True
        }

    total_files = len(file_results)
    avg_score = sum(r['score'] for r in file_results) / total_files
    
    # Map average score to letter grade
    if avg_score >= 90:
        avg_grade = 'A'
    elif avg_score >= 75:
        avg_grade = 'B'
    elif avg_score >= 60:
        avg_grade = 'C'
    elif avg_score >= 40:
        avg_grade = 'D'
    else:
        avg_grade = 'F'

    merged_issues = []
    file_breakdown = []
    critical_total = 0
    major_total = 0
    minor_total = 0
    info_total = 0

    for r in file_results:
        filename = r['file']
        issues = r.get('issues', [])
        
        # Add file field to each issue if not present
        for issue in issues:
            issue['file'] = filename
            merged_issues.append(issue)
            
        critical_total += r.get('critical_count', 0)
        major_total += r.get('major_count', 0)
        minor_total += r.get('minor_count', 0)
        info_total += r.get('info_count', 0)

        file_breakdown.append({
            'file': filename,
            'score': round(r['score'], 1),
            'grade': r['grade'],
            'critical': r.get('critical_count', 0),
            'major': r.get('major_count', 0),
            'minor': r.get('minor_count', 0),
            'info': r.get('info_count', 0),
            'total_issues': r.get('total_issues', 0)
        })

    # Sort file breakdown by score ascending (worst first)
    file_breakdown.sort(key=lambda x: x['score'])

    return {
        'score': round(avg_score, 1),
        'grade': avg_grade,
        'critical_count': critical_total,
        'major_count': major_total,
        'minor_count': minor_total,
        'info_count': info_total,
        'total_issues': len(merged_issues),
        'issues': merged_issues,
        'file_breakdown': file_breakdown,
        'is_multi_file': True
    }

def clone_repo(repo_url, temp_dir, branch=None, pr_number=None):
    """
    Clones a GitHub repository locally into temp_dir.
    Optionally fetches a PR branch.
    """
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    os.makedirs(temp_dir)

    try:
        # Clone repo
        clone_cmd = ['git', 'clone', '--depth', '1']
        if branch and not pr_number:
            clone_cmd.extend(['-b', branch])
        clone_cmd.extend([repo_url, temp_dir])
        
        subprocess.run(clone_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # If PR number, fetch and checkout pull request head
        if pr_number:
            fetch_cmd = ['git', 'fetch', 'origin', f'pull/{pr_number}/head:pr-{pr_number}']
            subprocess.run(fetch_cmd, cwd=temp_dir, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            checkout_cmd = ['git', 'checkout', f'pr-{pr_number}']
            subprocess.run(checkout_cmd, cwd=temp_dir, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
        return True
    except subprocess.CalledProcessError as e:
        print(f"Git operation failed: {e.stderr.decode('utf-8', errors='ignore')}")
        return False
    except Exception as e:
        print(f"Error cloning repository: {str(e)}")
        return False

import os
import requests
import base64
import tempfile
import shutil
from urllib.parse import urlparse
from analyzer.project_scanner import clone_repo, scan_directory

def parse_github_url(url):
    """
    Parses a GitHub URL to extract owner and repository name.
    Handles:
      https://github.com/owner/repo
      https://github.com/owner/repo.git
      git@github.com:owner/repo.git
      https://github.com/owner/repo/pull/12
    """
    url = url.strip()
    # Normalize SSH URLs
    if url.startswith('git@github.com:'):
        url = url.replace('git@github.com:', 'https://github.com/')
        
    parsed = urlparse(url)
    path = parsed.path.strip('/')
    parts = path.split('/')
    
    if len(parts) >= 2:
        owner = parts[0]
        repo = parts[1]
        if repo.endswith('.git'):
            repo = repo[:-4]
        return owner, repo
        
    raise ValueError(f"Invalid GitHub repository URL: {url}")

def get_headers():
    """Generates request headers, adding GITHUB_TOKEN if available."""
    token = os.environ.get('GITHUB_TOKEN')
    headers = {
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': 'PR-AI-Reviewer-Agent'
    }
    if token:
        headers['Authorization'] = f'token {token}'
    return headers

def get_pr_info(repo_url, pr_number):
    """
    Fetches PR metadata from GitHub.
    Returns: {title, author, branch, additions, deletions}
    """
    owner, repo = parse_github_url(repo_url)
    api_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
    
    res = requests.get(api_url, headers=get_headers())
    if res.status_code != 200:
        raise Exception(f"Failed to fetch PR info: {res.json().get('message', 'Unknown error')}")
        
    data = res.json()
    return {
        'title': data.get('title', ''),
        'author': data.get('user', {}).get('login', ''),
        'branch': data.get('head', {}).get('ref', ''),
        'additions': data.get('additions', 0),
        'deletions': data.get('deletions', 0)
    }

def get_changed_file_contents(repo_url, pr_number):
    """
    Fetches the files changed in a PR and downloads their contents.
    Returns a list of dicts: [{'filename': str, 'content': str}]
    """
    owner, repo = parse_github_url(repo_url)
    files_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files"
    
    headers = get_headers()
    res = requests.get(files_url, headers=headers)
    if res.status_code != 200:
        raise Exception(f"Failed to list PR files: {res.json().get('message', 'Unknown error')}")
        
    changed_files = res.json()
    files_data = []
    
    for file_entry in changed_files:
        filename = file_entry['filename']
        status = file_entry.get('status', '')
        
        # Skip deleted files
        if status == 'removed':
            continue
            
        contents_url = file_entry.get('contents_url')
        raw_url = file_entry.get('raw_url')
        
        # Download contents
        content = ""
        try:
            # Attempt to download via contents_url API which handles private repos natively with token
            if contents_url:
                res_content = requests.get(contents_url, headers=headers)
                if res_content.status_code == 200:
                    json_data = res_content.json()
                    if json_data.get('encoding') == 'base64':
                        content = base64.b64decode(json_data['content']).decode('utf-8', errors='ignore')
                        files_data.append({'filename': filename, 'content': content})
                        continue
            
            # Fallback to raw_url
            if raw_url:
                res_raw = requests.get(raw_url, headers=headers)
                if res_raw.status_code == 200:
                    content = res_raw.text
                    files_data.append({'filename': filename, 'content': content})
        except Exception as e:
            print(f"Error fetching content for {filename}: {e}")
            
    return files_data

def clone_and_analyze_repo(repo_url, branch, pr_number, analyze_file_fn):
    """
    Clones the repository (and optionally checkout PR branch),
    scans and analyzes all files, then deletes the temp directory.
    """
    temp_dir = tempfile.mkdtemp(prefix='pr_review_')
    try:
        success = clone_repo(repo_url, temp_dir, branch, pr_number)
        if not success:
            raise Exception("Failed to clone repository")
            
        results = scan_directory(temp_dir, analyze_file_fn)
        return results
    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

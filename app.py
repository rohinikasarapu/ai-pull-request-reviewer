import os
import io
import tempfile
import shutil
import zipfile
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename

from analyzer.engine import analyze_file
from analyzer.project_scanner import scan_directory, combine_results
from analyzer.github_integration import get_pr_info, get_changed_file_contents, clone_and_analyze_repo
from analyzer.report_generator import generate_markdown, generate_html, generate_json

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB limit
app.secret_key = 'pr_ai_reviewer_secret_key'

SUPPORTED_EXTENSIONS = {'.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.c', '.h', '.go', '.rb', '.php', '.cs'}

def allowed_file(filename):
    _, ext = os.path.splitext(filename.lower())
    return ext in SUPPORTED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze_pasted_code():
    """Analyze pasted code. Body: {code, filename}"""
    data = request.json or {}
    code = data.get('code', '')
    filename = data.get('filename', 'code.py')
    
    if not code:
        return jsonify({'error': 'No code provided'}), 400
        
    try:
        res = analyze_file(code, filename)
        return jsonify(res)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/analyze/files', methods=['POST'])
def analyze_uploaded_files():
    """Analyze multiple uploaded files via multipart form."""
    if 'files' not in request.files:
        return jsonify({'error': 'No files uploaded'}), 400
        
    uploaded_files = request.files.getlist('files')
    if not uploaded_files or uploaded_files[0].filename == '':
        return jsonify({'error': 'No files provided'}), 400
        
    file_results = []
    try:
        for f in uploaded_files:
            if allowed_file(f.filename):
                content = f.read().decode('utf-8', errors='ignore')
                res = analyze_file(content, f.filename)
                file_results.append(res)
                
        if not file_results:
            return jsonify({'error': 'No supported code files found in upload.'}), 400
            
        combined = combine_results(file_results)
        return jsonify(combined)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/analyze/folder', methods=['POST'])
def analyze_uploaded_folder():
    """Analyze an uploaded ZIP folder."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
        
    zip_file = request.files['file']
    if zip_file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
        
    if not zip_file.filename.lower().endswith('.zip'):
        return jsonify({'error': 'Only ZIP archive format is supported.'}), 400

    temp_dir = tempfile.mkdtemp(prefix='pr_zip_')
    zip_path = os.path.join(temp_dir, 'upload.zip')
    extract_path = os.path.join(temp_dir, 'extracted')
    
    try:
        zip_file.save(zip_path)
        
        # Extract ZIP
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_path)
            
        # Scan directory
        results = scan_directory(extract_path, analyze_file)
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

@app.route('/analyze/github', methods=['POST'])
def analyze_github():
    """Analyze GitHub repository or PR. Body: {repo_url, branch, pr_number}"""
    data = request.json or {}
    repo_url = data.get('repo_url', '').strip()
    branch = data.get('branch', 'main').strip() or 'main'
    pr_number = data.get('pr_number')
    
    if not repo_url:
        return jsonify({'error': 'GitHub repository URL is required.'}), 400
        
    try:
        pr_info = None
        # If PR number is provided, perform pull request analysis
        if pr_number:
            pr_number = int(pr_number)
            # 1. Fetch PR info
            pr_info = get_pr_info(repo_url, pr_number)
            
            # 2. Fetch changed files contents
            changed_files = get_changed_file_contents(repo_url, pr_number)
            if not changed_files:
                return jsonify({'error': 'No supported changed files found in the pull request.'}), 400
                
            # 3. Analyze each changed file
            file_results = []
            for f in changed_files:
                if allowed_file(f['filename']):
                    res = analyze_file(f['content'], f['filename'])
                    file_results.append(res)
                    
            if not file_results:
                return jsonify({'error': 'No supported code files were changed in this PR.'}), 400
                
            combined = combine_results(file_results)
            # Add PR details to response
            combined['pr_info'] = pr_info
            return jsonify(combined)
        else:
            # Full repository clone and analysis
            combined = clone_and_analyze_repo(repo_url, branch, None, analyze_file)
            return jsonify(combined)
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/report/markdown', methods=['POST'])
def download_markdown():
    data = request.json or {}
    results = data.get('results')
    pr_info = data.get('pr_info')
    
    if not results:
        return jsonify({'error': 'No results provided'}), 400
        
    temp_dir = tempfile.mkdtemp()
    filepath = os.path.join(temp_dir, 'report.md')
    try:
        generate_markdown(results, filepath, pr_info)
        with open(filepath, 'rb') as f:
            data_bytes = f.read()
        bio = io.BytesIO(data_bytes)
        return send_file(bio, as_attachment=True, download_name='code_review_report.md', mimetype='text/markdown')
    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

@app.route('/report/html', methods=['POST'])
def download_html():
    data = request.json or {}
    results = data.get('results')
    pr_info = data.get('pr_info')
    
    if not results:
        return jsonify({'error': 'No results provided'}), 400
        
    temp_dir = tempfile.mkdtemp()
    filepath = os.path.join(temp_dir, 'report.html')
    try:
        generate_html(results, filepath, pr_info)
        with open(filepath, 'rb') as f:
            data_bytes = f.read()
        bio = io.BytesIO(data_bytes)
        return send_file(bio, as_attachment=True, download_name='code_review_report.html', mimetype='text/html')
    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

@app.route('/report/json', methods=['POST'])
def download_json():
    data = request.json or {}
    results = data.get('results')
    pr_info = data.get('pr_info')
    
    if not results:
        return jsonify({'error': 'No results provided'}), 400
        
    temp_dir = tempfile.mkdtemp()
    filepath = os.path.join(temp_dir, 'report.json')
    try:
        generate_json(results, filepath, pr_info)
        with open(filepath, 'rb') as f:
            data_bytes = f.read()
        bio = io.BytesIO(data_bytes)
        return send_file(bio, as_attachment=True, download_name='code_review_report.json', mimetype='application/json')
    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

// State variables
let selectedFiles = [];
let selectedZipFile = null;
let lastAnalysisResults = null;
let lastPrInfo = null;

document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initDragAndDrop();
    initEventListeners();
});

// Tab Switch Logic
function initTabs() {
    const tabButtons = document.querySelectorAll('.input-tab-btn');
    const tabContents = document.querySelectorAll('.input-tab-content');

    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetTab = btn.getAttribute('data-tab');
            
            tabButtons.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));

            btn.classList.add('active');
            document.getElementById(targetTab).classList.add('active');
        });
    });
}

// Drag & Drop Upload Handlers
function initDragAndDrop() {
    const filesDropzone = document.getElementById('files-dropzone');
    const filesInput = document.getElementById('files-input');
    const zipDropzone = document.getElementById('zip-dropzone');
    const zipInput = document.getElementById('zip-input');

    // Trigger click on input when clicking dropzone
    filesDropzone.addEventListener('click', () => filesInput.click());
    zipDropzone.addEventListener('click', () => zipInput.click());

    // File input changes
    filesInput.addEventListener('change', (e) => {
        selectedFiles = Array.from(e.target.files);
        showFileList('files');
    });

    zipInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            selectedZipFile = e.target.files[0];
            showFileList('zip');
        }
    });

    // Setup drag events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        filesDropzone.addEventListener(eventName, preventDefaults, false);
        zipDropzone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    // Toggle dragover classes
    ['dragenter', 'dragover'].forEach(eventName => {
        filesDropzone.addEventListener(eventName, () => filesDropzone.classList.add('dragover'), false);
        zipDropzone.addEventListener(eventName, () => zipDropzone.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        filesDropzone.addEventListener(eventName, () => filesDropzone.classList.remove('dragover'), false);
        zipDropzone.addEventListener(eventName, () => zipDropzone.classList.remove('dragover'), false);
    });

    // Handle dropped files
    filesDropzone.addEventListener('drop', (e) => {
        selectedFiles = Array.from(e.dataTransfer.files);
        showFileList('files');
    });

    zipDropzone.addEventListener('drop', (e) => {
        if (e.dataTransfer.files.length > 0) {
            const file = e.dataTransfer.files[0];
            if (file.name.toLowerCase().endsWith('.zip')) {
                selectedZipFile = file;
                showFileList('zip');
            } else {
                alert("Only ZIP files are supported in this tab.");
            }
        }
    });
}

// Event Listeners for Buttons & Keypress
function initEventListeners() {
    // Ctrl+Enter to analyze pasted code
    const textarea = document.getElementById('code-textarea');
    textarea.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            document.getElementById('analyze-paste-btn').click();
        }
    });

    // Analyze buttons
    document.getElementById('analyze-paste-btn').addEventListener('click', analyzePaste);
    document.getElementById('analyze-files-btn').addEventListener('click', analyzeFiles);
    document.getElementById('analyze-zip-btn').addEventListener('click', analyzeZip);
    document.getElementById('analyze-github-btn').addEventListener('click', analyzeGithub);

    // Download report buttons
    document.getElementById('download-md-btn').addEventListener('click', () => downloadReport('markdown'));
    document.getElementById('download-html-btn').addEventListener('click', () => downloadReport('html'));
    document.getElementById('download-json-btn').addEventListener('click', () => downloadReport('json'));

    // New review button
    const newReviewBtn = document.getElementById('new-review-btn');
    if (newReviewBtn) {
        newReviewBtn.addEventListener('click', startNewReview);
    }
}

// Show selected files in UI list
function showFileList(type) {
    const listContainer = document.getElementById(`${type}-list-container`);
    const list = document.getElementById(`${type}-list`);
    const btn = document.getElementById(`analyze-${type}-btn`);
    
    list.innerHTML = '';

    if (type === 'files') {
        if (selectedFiles.length === 0) {
            listContainer.style.display = 'none';
            btn.disabled = true;
            return;
        }

        listContainer.style.display = 'block';
        btn.disabled = false;

        selectedFiles.forEach((file, index) => {
            const item = document.createElement('li');
            item.className = 'file-item';
            item.innerHTML = `
                <span>📄 ${file.name} <span style="color: var(--text-secondary)">(${formatSize(file.size)})</span></span>
                <span class="remove-file" onclick="removeFile('files', ${index})">&times;</span>
            `;
            list.appendChild(item);
        });
    } else if (type === 'zip') {
        if (!selectedZipFile) {
            listContainer.style.display = 'none';
            btn.disabled = true;
            return;
        }

        listContainer.style.display = 'block';
        btn.disabled = false;

        const item = document.createElement('li');
        item.className = 'file-item';
        item.innerHTML = `
            <span>🗜️ ${selectedZipFile.name} <span style="color: var(--text-secondary)">(${formatSize(selectedZipFile.size)})</span></span>
            <span class="remove-file" onclick="removeFile('zip')">&times;</span>
        `;
        list.appendChild(item);
    }
}

// Global scope removal function
window.removeFile = function(type, index) {
    if (type === 'files') {
        selectedFiles.splice(index, 1);
        showFileList('files');
    } else if (type === 'zip') {
        selectedZipFile = null;
        showFileList('zip');
    }
};

// --- API Calls ---

async function analyzePaste() {
    const code = document.getElementById('code-textarea').value;
    const filename = document.getElementById('filename-input').value;
    
    if (!code.trim()) {
        alert("Please paste some source code to analyze.");
        return;
    }

    showLoading("Analyzing pasted source code, running rule checks...");
    hideError();
    hideResults();

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, filename })
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Server error');
        
        lastAnalysisResults = data;
        lastPrInfo = null; // pasted code is not PR-related
        renderResults(data);
    } catch (e) {
        showError(e.message);
    } finally {
        hideLoading();
    }
}

async function analyzeFiles() {
    if (selectedFiles.length === 0) return;

    const formData = new FormData();
    selectedFiles.forEach(file => {
        formData.append('files', file);
    });

    showLoading("Uploading files and running quality analysis...");
    hideError();
    hideResults();

    try {
        const response = await fetch('/analyze/files', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Server error');
        
        lastAnalysisResults = data;
        lastPrInfo = null;
        renderResults(data);
    } catch (e) {
        showError(e.message);
    } finally {
        hideLoading();
    }
}

async function analyzeZip() {
    if (!selectedZipFile) return;

    const formData = new FormData();
    formData.append('file', selectedZipFile);

    showLoading("Uploading archive, extracting and scanning directory...");
    hideError();
    hideResults();

    try {
        const response = await fetch('/analyze/folder', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Server error');
        
        lastAnalysisResults = data;
        lastPrInfo = null;
        renderResults(data);
    } catch (e) {
        showError(e.message);
    } finally {
        hideLoading();
    }
}

async function analyzeGithub() {
    const repo_url = document.getElementById('repo-url-input').value;
    const branch = document.getElementById('branch-input').value;
    const pr_number = document.getElementById('pr-number-input').value;

    if (!repo_url.trim()) {
        alert("Please enter a valid GitHub repository URL.");
        return;
    }

    let loadingMsg = "Cloning repository and scanning source code files...";
    if (pr_number.trim()) {
        loadingMsg = `Connecting to GitHub API, fetching PR #${pr_number} file diffs and analyzing...`;
    }

    showLoading(loadingMsg);
    hideError();
    hideResults();

    try {
        const response = await fetch('/analyze/github', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                repo_url,
                branch,
                pr_number: pr_number.trim() ? pr_number : null
            })
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Server error');
        
        lastAnalysisResults = data;
        lastPrInfo = data.pr_info || null;
        renderResults(data);
    } catch (e) {
        showError(e.message);
    } finally {
        hideLoading();
    }
}

// --- Report Downloads ---

async function downloadReport(format) {
    if (!lastAnalysisResults) {
        alert("No analysis results are available to download.");
        return;
    }

    try {
        const response = await fetch(`/report/${format}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                results: lastAnalysisResults,
                pr_info: lastPrInfo
            })
        });

        if (!response.ok) throw new Error("Failed to generate download report.");

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = url;
        
        // Pick extension
        let ext = format === 'markdown' ? 'md' : format;
        a.download = `code_review_report.${ext}`;
        
        document.body.appendChild(a);
        a.click();
        
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
    } catch (e) {
        alert("Download error: " + e.message);
    }
}

// --- Render UI Results ---

function renderResults(data) {
    const resultsContainer = document.getElementById('results-container');
    const scoreVal = document.getElementById('score-value');
    const scoreCircle = document.getElementById('score-circle');
    const gradeBadge = document.getElementById('grade-badge');
    const critCount = document.getElementById('crit-count');
    const majCount = document.getElementById('maj-count');
    const minCount = document.getElementById('min-count');
    const infCount = document.getElementById('inf-count');
    
    // Set score and grade
    scoreVal.innerText = data.score;
    gradeBadge.innerText = `Grade ${data.grade}`;
    
    // Apply grade colors
    const color = getGradeColor(data.grade);
    scoreCircle.style.borderColor = color;
    scoreCircle.style.color = color;
    gradeBadge.style.backgroundColor = color;

    // Set issues counts
    critCount.innerText = data.critical_count || 0;
    majCount.innerText = data.major_count || 0;
    minCount.innerText = data.minor_count || 0;
    infCount.innerText = data.info_count || 0;

    // Set file breakdown table if multi-file results exist
    const breakdownCard = document.getElementById('breakdown-card');
    const tbody = document.getElementById('breakdown-tbody');
    tbody.innerHTML = '';

    if (data.file_breakdown && data.file_breakdown.length > 0) {
        breakdownCard.style.display = 'block';
        data.file_breakdown.forEach(f => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><code>${f.file}</code></td>
                <td><span class="file-score-badge" style="background-color: ${getGradeColor(f.grade)}22; color: ${getGradeColor(f.grade)}; border: 1px solid ${getGradeColor(f.grade)}">${f.score}</span></td>
                <td><strong>${f.grade}</strong></td>
                <td><span class="cnt-badge crit">${f.critical}</span></td>
                <td><span class="cnt-badge maj">${f.major}</span></td>
                <td><span class="cnt-badge min">${f.minor}</span></td>
                <td><span class="cnt-badge inf">${f.info}</span></td>
                <td>${f.total_issues}</td>
            `;
            tbody.appendChild(row);
        });
    } else {
        breakdownCard.style.display = 'none';
    }

    resultsContainer.style.display = 'block';
    
    // Smooth scroll to results
    resultsContainer.scrollIntoView({ behavior: 'smooth' });
}

// Helper colors for grades
function getGradeColor(grade) {
    switch (grade) {
        case 'A': return '#22C55E'; // Green
        case 'B': return '#8bc34a'; // Light Green
        case 'C': return '#EAB308'; // Amber
        case 'D': return '#F97316'; // Orange
        case 'F': return '#EF4444'; // Red
        default: return '#6366F1';
    }
}

// --- UI Utility Functions ---

function showLoading(text) {
    const loading = document.getElementById('loading-container');
    document.getElementById('loading-text').innerText = text;
    loading.style.display = 'block';
}

function hideLoading() {
    document.getElementById('loading-container').style.display = 'none';
}

function showError(text) {
    const errBox = document.getElementById('error-box');
    document.getElementById('error-text').innerText = text;
    errBox.style.display = 'flex';
}

function hideError() {
    document.getElementById('error-box').style.display = 'none';
}

function hideResults() {
    document.getElementById('results-container').style.display = 'none';
}

function startNewReview() {
    // Clear all inputs and state
    document.getElementById('code-textarea').value = '';
    document.getElementById('filename-input').value = 'app.py';
    document.getElementById('repo-url-input').value = '';
    document.getElementById('pr-number-input').value = '';
    
    selectedFiles = [];
    selectedZipFile = null;
    lastAnalysisResults = null;
    lastPrInfo = null;
    
    // Hide results
    hideResults();
    hideError();
    hideLoading();
    
    // Reset file lists
    showFileList('files');
    showFileList('zip');
    
    // Switch to first tab
    document.querySelectorAll('.input-tab-btn')[0].click();
    
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function formatSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

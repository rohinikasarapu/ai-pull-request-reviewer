import os

EXTENSION_MAP = {
    '.py': 'python',
    '.js': 'javascript',
    '.jsx': 'javascript',
    '.ts': 'typescript',
    '.tsx': 'typescript',
    '.java': 'java',
    '.c': 'c',
    '.cpp': 'cpp',
    '.h': 'c',
    '.hpp': 'cpp',
    '.go': 'go',
    '.rb': 'ruby',
    '.php': 'php',
    '.cs': 'csharp'
}

def detect_language(filename):
    """
    Detect the programming language of a file based on its extension.
    Returns the language name in lowercase, or None if unknown.
    """
    _, ext = os.path.splitext(filename.lower())
    return EXTENSION_MAP.get(ext, None)

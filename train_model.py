import os
import pickle
import json
import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from analyzer.feature_extractor import extract_features, get_feature_names

# Ensure models directory exists
MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models')
os.makedirs(MODELS_DIR, exist_ok=True)

LABELS = [
    'hardcoded_secret', 'sql_injection', 'dangerous_eval', 'deep_nesting',
    'triple_nested_loop', 'bare_except', 'high_complexity', 'bad_naming',
    'no_docstring', 'unused_import', 'magic_number'
]

# 21 Labeled Training Code Samples (Python)
TRAINING_DATA = [
    # --- GOOD CODE (7 samples) ---
    {
        'code': '''"""
Module for clean math utilities.
"""
import math

def calculate_area(radius):
    """Calculates the area of a circle given its radius."""
    if radius < 0:
        raise ValueError("Radius cannot be negative")
    return math.pi * (radius ** 2)
''',
        'score': 100.0,
        'labels': {l: 0 for l in LABELS}
    },
    {
        'code': '''"""
Database configuration loader module.
"""
import os

class DatabaseConfig:
    """Represents configuration settings for database connections."""
    def __init__(self, host, port):
        self.host = host
        self.port = port
        
    def get_connection_string(self):
        """Builds a standard connection string."""
        return f"postgresql://{self.host}:{self.port}/app_db"
''',
        'score': 98.0,
        'labels': {l: 0 for l in LABELS}
    },
    {
        'code': '''"""
User profile serializer utility.
"""

def serialize_user_profile(user_dict):
    """
    Serializes raw user dictionaries into stable structures.
    """
    if not user_dict:
        return {}
    return {
        'id': user_dict.get('id', 0),
        'username': user_dict.get('name', 'anonymous'),
        'email': user_dict.get('email_address', '')
    }
''',
        'score': 97.0,
        'labels': {l: 0 for l in LABELS}
    },
    {
        'code': '''"""
File writer and parser operations.
"""

def save_and_verify_log(filename, content):
    """Writes content to log file safely."""
    with open(filename, 'w', encoding='utf-8') as file_handle:
        file_handle.write(content)
    return True
''',
        'score': 96.0,
        'labels': {l: 0 for l in LABELS}
    },
    {
        'code': '''"""
Safe string formatting utility.
"""

def format_clean_message(user_name, action):
    """Formats event message safely."""
    sanitized_name = user_name.strip().replace('<', '&lt;')
    return f"User {sanitized_name} performed {action}."
''',
        'score': 95.0,
        'labels': {l: 0 for l in LABELS}
    },
    {
        'code': '''"""
HTTP fetch wrapper using requests.
"""
import requests

def fetch_external_ip():
    """Fetches public IP address from external API."""
    try:
        response = requests.get("https://api.ipify.org?format=json", timeout=5.0)
        return response.json().get("ip", "")
    except requests.RequestException:
        return None
''',
        'score': 98.0,
        'labels': {l: 0 for l in LABELS}
    },
    {
        'code': '''"""
Validation helpers.
"""

def is_valid_email(email_str):
    """Checks if email string is structured correctly."""
    if not email_str:
        return False
    return '@' in email_str and email_str.endswith('.com')
''',
        'score': 96.0,
        'labels': {l: 0 for l in LABELS}
    },

    # --- MEDIUM CODE (7 samples) ---
    {
        'code': '''# Medium 1 - Hardcoded secret
def authenticate_with_service(username):
    service_password = "superSecretPassword123"
    print(f"Logging in {username}...")
    return True
''',
        'score': 70.0,
        'labels': {**{l: 0 for l in LABELS}, 'hardcoded_secret': 1, 'no_docstring': 1}
    },
    {
        'code': '''# Medium 2 - SQL concatenation risk
def get_user_query(user_id):
    query = "SELECT * FROM users WHERE id = " + str(user_id)
    return query
''',
        'score': 65.0,
        'labels': {**{l: 0 for l in LABELS}, 'sql_injection': 1, 'no_docstring': 1}
    },
    {
        'code': '''# Medium 3 - eval() statement usage
def execute_dynamic_calculation(expression_str):
    """Evaluates arbitrary math expression."""
    return eval(expression_str)
''',
        'score': 60.0,
        'labels': {**{l: 0 for l in LABELS}, 'dangerous_eval': 1}
    },
    {
        'code': '''"""
Medium 4 - Unused import, nesting, and magic number.
"""
import sys  # unused
import os

def check_nested_grid(grid):
    """Scans 2D grid."""
    for i in range(10):  # magic number
        for j in range(10):  # magic number
            if grid[i][j] == 999:  # magic number, nesting
                return True
    return False
''',
        'score': 55.0,
        'labels': {**{l: 0 for l in LABELS}, 'unused_import': 1, 'deep_nesting': 1, 'magic_number': 1}
    },
    {
        'code': '''# Medium 5 - Naming conventions and missing docstring
class userModel:  # Bad PascalCase class name
    def fetch_user_data(self, userId):  # Bad snake_case method name
        return {"id": userId}
''',
        'score': 65.0,
        'labels': {**{l: 0 for l in LABELS}, 'bad_naming': 1, 'no_docstring': 1}
    },
    {
        'code': '''"""
Medium 6 - Deep nesting.
"""

def deep_nested_guard(a, b, c, d):
    """Highly nested condition code."""
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    return a + b + c + d
    return 0
''',
        'score': 60.0,
        'labels': {**{l: 0 for l in LABELS}, 'deep_nesting': 1}
    },
    {
        'code': '''# Medium 7 - Bare except
def read_configuration(path):
    try:
        with open(path, 'r') as f:
            return f.read()
    except:
        return None
''',
        'score': 68.0,
        'labels': {**{l: 0 for l in LABELS}, 'bare_except': 1, 'no_docstring': 1}
    },

    # --- BAD CODE (7 samples) ---
    {
        'code': '''# Bad 1 - Secrets + SQL + eval combined
import sys

def manage_admin_session(admin_key, query_param):
    session_token = "admin_super_secret_token_key"
    eval("print('System running')")
    sql_query = "SELECT * FROM admins WHERE token = '" + session_token + "' OR name = '" + query_param + "'"
    return sql_query
''',
        'score': 20.0,
        'labels': {**{l: 0 for l in LABELS}, 'hardcoded_secret': 1, 'sql_injection': 1, 'dangerous_eval': 1, 'no_docstring': 1}
    },
    {
        'code': '''# Bad 2 - Triple nested loop + deep nesting + complexity
def complex_matrix_search(matrix, value):
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            for k in range(len(matrix[i][j])):
                if matrix[i][j][k] == value:
                    if i % 2 == 0:
                        if j % 2 == 0:
                            return (i, j, k)
    return None
''',
        'score': 15.0,
        'labels': {**{l: 0 for l in LABELS}, 'triple_nested_loop': 1, 'deep_nesting': 1, 'high_complexity': 1, 'no_docstring': 1}
    },
    {
        'code': '''# Bad 3 - Bare except + unused imports + magic numbers + bad naming
import math
import sys
import datetime

def PROCESS_DATA(X):
    try:
        val = X * 4.9876  # magic number
        if val > 1234.56:  # magic number
            return val
    except:
        return 0.000001
''',
        'score': 25.0,
        'labels': {**{l: 0 for l in LABELS}, 'bare_except': 1, 'unused_import': 1, 'magic_number': 1, 'bad_naming': 1, 'no_docstring': 1}
    },
    {
        'code': '''# Bad 4 - Syntax Error
def invalid_python_syntax(
    x = 10
    print(x)
''',
        'score': 5.0,
        'labels': {l: 0 for l in LABELS}  # Syntax errors scored low directly
    },
    {
        'code': '''# Bad 5 - Command injection via eval + secret + missing docstring
def run_command(command_str):
    apiKey = "xyz_api_secret_key"
    eval("os.system('" + command_str + "')")
''',
        'score': 18.0,
        'labels': {**{l: 0 for l in LABELS}, 'hardcoded_secret': 1, 'dangerous_eval': 1, 'no_docstring': 1}
    },
    {
        'code': '''# Bad 6 - SQL Injection + Triple loop + Bad Naming
def QUERY_LOOP(data, match_val):
    for i in range(len(data)):
        for j in range(len(data[i])):
            for k in range(len(data[i][j])):
                if data[i][j][k] == match_val:
                    sql = "SELECT * FROM raw WHERE val = '" + str(match_val) + "'"
                    print("Found element")
                    return sql
''',
        'score': 12.0,
        'labels': {**{l: 0 for l in LABELS}, 'triple_nested_loop': 1, 'sql_injection': 1, 'bad_naming': 1, 'no_docstring': 1}
    },
    {
        'code': '''# Bad 7 - Index error loop + bare except + secret
import time # unused

def check_list_bounds(elements):
    token = "abcdef_token_123"
    for i in range(len(elements) + 1):
        try:
            val = elements[i]
            if val == 42:
                return True
        except:
            pass
    return False
''',
        'score': 10.0,
        'labels': {**{l: 0 for l in LABELS}, 'hardcoded_secret': 1, 'bare_except': 1, 'unused_import': 1, 'no_docstring': 1}
    }
]

def train():
    feature_names = get_feature_names()
    X = []
    y_score = []
    y_issues = {label: [] for label in LABELS}

    print("Extracting features from training samples...")
    for idx, sample in enumerate(TRAINING_DATA):
        features = extract_features(sample['code'], f"sample_{idx}.py")
        # Build feature vector
        vector = [features[name] for name in feature_names]
        X.append(vector)
        y_score.append(sample['score'])
        
        # Add binary labels
        for label in LABELS:
            y_issues[label].append(sample['labels'].get(label, 0))

    X = np.array(X)
    y_score = np.array(y_score)

    print(f"Training Regressor on {len(X)} samples with {len(feature_names)} features...")
    regressor = RandomForestRegressor(n_estimators=100, random_state=42)
    regressor.fit(X, y_score)

    print("Training Classifiers for each issue label...")
    classifiers = {}
    for label in LABELS:
        y_label = np.array(y_issues[label])
        clf = RandomForestClassifier(n_estimators=50, random_state=42)
        clf.fit(X, y_label)
        classifiers[label] = clf

    # Save models
    regressor_path = os.path.join(MODELS_DIR, 'score_regressor.pkl')
    classifiers_path = os.path.join(MODELS_DIR, 'issue_classifiers.pkl')

    with open(regressor_path, 'wb') as f:
        pickle.dump(regressor, f)
    with open(classifiers_path, 'wb') as f:
        pickle.dump(classifiers, f)

    # Save metadata
    importances = regressor.feature_importances_
    feat_importance = {name: float(imp) for name, imp in zip(feature_names, importances)}
    # Sort feature importance
    sorted_importance = sorted(feat_importance.items(), key=lambda item: item[1], reverse=True)

    metadata = {
        'training_samples': len(TRAINING_DATA),
        'features': feature_names,
        'feature_importance_top_10': sorted_importance[:10]
    }
    
    with open(os.path.join(MODELS_DIR, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    print("\nTraining Completed Successfully!")
    print(f"Regressor model saved to: {regressor_path}")
    print(f"Classifiers model saved to: {classifiers_path}")
    print("\nTop 5 Feature Importances for Score Prediction:")
    for name, imp in sorted_importance[:5]:
        print(f" - {name}: {imp:.4f}")

if __name__ == '__main__':
    train()

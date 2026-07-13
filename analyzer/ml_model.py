import os
import pickle
import numpy as np
from analyzer.feature_extractor import extract_features, get_feature_names

# Base directory setup
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, 'models')

# Issue metadata for ML-detected issues
ISSUE_METADATA = {
    'hardcoded_secret': {
        'severity': 'critical',
        'category': 'security',
        'message': "ML Model: Potential hardcoded secret or API token detected",
        'recommendation': "Remove hardcoded credentials. Use environment variables or a secure secret manager."
    },
    'sql_injection': {
        'severity': 'critical',
        'category': 'security',
        'message': "ML Model: High risk of SQL Injection via raw queries",
        'recommendation': "Use parameterized queries or ORM frameworks instead of building raw SQL string sequences."
    },
    'dangerous_eval': {
        'severity': 'critical',
        'category': 'security',
        'message': "ML Model: Detected dangerous execution function call (eval/exec)",
        'recommendation': "Avoid using eval() or exec(). Rewrite logic with static programming methodologies."
    },
    'deep_nesting': {
        'severity': 'major',
        'category': 'complexity',
        'message': "ML Model: Highly nested logic blocks (depth > 4)",
        'recommendation': "Flatten code by extracting logic blocks into smaller, modular sub-routines."
    },
    'triple_nested_loop': {
        'severity': 'major',
        'category': 'performance',
        'message': "ML Model: Triple nested loop structure (O(N^3) complexity)",
        'recommendation': "Avoid triple nesting. Use dictionary/hash lookups or separate performance bottlenecks."
    },
    'bare_except': {
        'severity': 'major',
        'category': 'style',
        'message': "ML Model: Bare except handler catches all errors blindly",
        'recommendation': "Replace 'except:' with specific exception classes (e.g. 'except ValueError:') to avoid catching unexpected system errors."
    },
    'high_complexity': {
        'severity': 'major',
        'category': 'complexity',
        'message': "ML Model: Function exhibits high cyclomatic complexity",
        'recommendation': "Simplify control flows. Break the function into smaller single-responsibility methods."
    },
    'bad_naming': {
        'severity': 'minor',
        'category': 'style',
        'message': "ML Model: Naming convention deviation detected",
        'recommendation': "Check naming style. Use snake_case for functions and PascalCase for classes."
    },
    'no_docstring': {
        'severity': 'minor',
        'category': 'style',
        'message': "ML Model: Public function/class is missing a docstring",
        'recommendation': "Add standard docstrings to document the API contract."
    },
    'unused_import': {
        'severity': 'minor',
        'category': 'style',
        'message': "ML Model: Unused package import detected",
        'recommendation': "Remove the unused imports to optimize package dependencies."
    },
    'magic_number': {
        'severity': 'info',
        'category': 'style',
        'message': "ML Model: Direct use of magic number constant",
        'recommendation': "Define magic numbers as constant variables at the top of the scope."
    }
}

class PRReviewerMLModel:
    def __init__(self):
        self.regressor = None
        self.classifiers = {}
        self.available = False
        self.load_models()

    def load_models(self):
        regressor_path = os.path.join(MODELS_DIR, 'score_regressor.pkl')
        classifiers_path = os.path.join(MODELS_DIR, 'issue_classifiers.pkl')

        if os.path.exists(regressor_path) and os.path.exists(classifiers_path):
            try:
                with open(regressor_path, 'rb') as f:
                    self.regressor = pickle.load(f)
                with open(classifiers_path, 'rb') as f:
                    self.classifiers = pickle.load(f)
                self.available = True
            except Exception as e:
                print(f"Error loading ML models: {e}")
                self.available = False
        else:
            self.available = False

    def review(self, code, filename=""):
        """
        Runs ML predictions on Python code.
        Extracts features, predicts score, and predicts issues.
        Returns a dict: {available: bool, score: float, issues: list}
        """
        if not self.available:
            return {'available': False, 'score': None, 'issues': []}

        # Extract features
        features = extract_features(code, filename)
        feature_names = get_feature_names()
        X = np.array([[features[name] for name in feature_names]])

        # Predict score
        pred_score = self.regressor.predict(X)[0]
        # Clamp score between 0 and 100
        pred_score = float(max(0.0, min(100.0, pred_score)))

        # Predict issues
        predicted_issues = []
        for label, clf in self.classifiers.items():
            if label not in ISSUE_METADATA:
                continue
                
            # Classifiers are trained to predict 1 if issue exists, 0 otherwise
            probs = clf.predict_proba(X)[0]
            # Verify if class 1 is present in classes_
            class_1_idx = np.where(clf.classes_ == 1)[0]
            if len(class_1_idx) > 0:
                prob = float(probs[class_1_idx[0]])
            else:
                prob = 0.0

            if prob >= 0.5:
                meta = ISSUE_METADATA[label]
                predicted_issues.append({
                    'file': filename,
                    'line': 1,  # ML model gives file-level prediction, default to line 1
                    'column': 0,
                    'severity': meta['severity'],
                    'category': meta['category'],
                    'message': meta['message'],
                    'recommendation': meta['recommendation'],
                    'confidence': prob,
                    'source': 'ml_model'
                })

        return {
            'available': True,
            'score': pred_score,
            'issues': predicted_issues
        }

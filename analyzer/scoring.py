def calculate_score(issues):
    """
    Calculates the quality score from 0-100 based on issues found.
    Formula:
      score = 100 - (critical * 15) - (major * 8) - (minor * 3) - (info * 1)
      score = max(0, score)
    Also returns the letter grade:
      A (90+), B (75-89), C (60-74), D (40-59), F (0-39)
    """
    critical = 0
    major = 0
    minor = 0
    info = 0
    
    for issue in issues:
        severity = issue.get('severity', '').lower()
        if severity == 'critical':
            critical += 1
        elif severity == 'major':
            major += 1
        elif severity == 'minor':
            minor += 1
        elif severity == 'info':
            info += 1
            
    score = 100 - (critical * 15) - (major * 8) - (minor * 3) - (info * 1)
    score = max(0, score)
    
    if score >= 90:
        grade = 'A'
    elif score >= 75:
        grade = 'B'
    elif score >= 60:
        grade = 'C'
    elif score >= 40:
        grade = 'D'
    else:
        grade = 'F'
        
    return {
        'score': score,
        'grade': grade,
        'critical_count': critical,
        'major_count': major,
        'minor_count': minor,
        'info_count': info,
        'total_issues': len(issues)
    }

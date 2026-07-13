import os
import sys  # unused import

def fetchUserData(userId):  # bad naming, missing docstring
    # SQL injection via f-string
    query = f"SELECT * FROM users WHERE id = {userId} AND role = 'user'"
    return query

def process_nested_data(matrix):
    # Triple nested loops (O(N^3)) and high cyclomatic complexity
    total = 0
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            for k in range(len(matrix[i][j])):
                val = matrix[i][j][k]
                if val > 0:
                    if val % 2 == 0:
                        total += val
                    else:
                        total -= val
    return total

def run_arbitrary_code(user_input):
    # eval() security risk
    eval(user_input)

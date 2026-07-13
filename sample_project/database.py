import sqlite3
import datetime  # unused import

def export_users_to_file(user_ids, filepath):
    # File open inside loop (performance bug)
    for user_id in user_ids:
        with open(filepath, "a") as f:
            f.write(f"User: {user_id}\n")

def delete_user_by_name(name):
    # SQL injection via string concatenation
    query = "DELETE FROM users WHERE username = '" + name + "'"
    return query

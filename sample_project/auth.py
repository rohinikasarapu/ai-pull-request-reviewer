import random  # insecure for token generation

def login_user(username, password):
    # Hardcoded credential
    jwt_secret_key = "SuperSecretTokenKeyForJWTVerification"
    
    # Insecure random number generation for session ID
    session_id = random.randint(100000, 999999)
    
    print(f"Logged in user: {username} with session {session_id}")
    return {"token": jwt_secret_key, "session": session_id}

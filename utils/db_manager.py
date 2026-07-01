import sqlite3
import json
import os
import datetime
import bcrypt
from utils.security import encrypt_data, decrypt_data

DB_PATH = "database.db"

def init_db():
    """Initialize the SQLite database and create tables if they don't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Create a table for saving Streamlit session state
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_sessions (
            session_id TEXT PRIMARY KEY,
            pan TEXT,
            form_type TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            state_data TEXT
        )
    ''')
    
    # Create a table for User Authentication
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            password_hash TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def register_user(email, password):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Hash password securely
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
        cursor.execute('INSERT INTO users (email, password_hash) VALUES (?, ?)', (email, hashed))
        conn.commit()
        return True, "User registered successfully."
    except sqlite3.IntegrityError:
        return False, "Email already registered."
    finally:
        conn.close()

def authenticate_user(email, password):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT id, password_hash FROM users WHERE email = ?', (email,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        user_id, stored_hash = row[0], row[1].encode('utf-8')
        if bcrypt.checkpw(password.encode('utf-8'), stored_hash):
            return True, user_id
    return False, "Invalid email or password."

def save_session(session_id, pan, form_type, state_dict):
    """Save the user's Streamlit session state to the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Filter out Streamlit internal keys
    clean_state = {k: v for k, v in state_dict.items() if not k.startswith("FormSubmitter")}
    state_json = json.dumps(clean_state, default=str) # Handle dates if any
    
    # 🔒 AES-256 Encryption Application
    encrypted_pan = encrypt_data(pan)
    encrypted_state = encrypt_data(state_json)
    
    cursor.execute('''
        INSERT INTO user_sessions (session_id, pan, form_type, state_data)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(session_id) DO UPDATE SET
            pan=excluded.pan,
            form_type=excluded.form_type,
            state_data=excluded.state_data,
            last_updated=CURRENT_TIMESTAMP
    ''', (session_id, encrypted_pan, form_type, encrypted_state))
    conn.commit()
    conn.close()

def load_session(session_id):
    """Load the user's session state from the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT state_data FROM user_sessions WHERE session_id = ?', (session_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        encrypted_state = row[0]
        try:
            # 🔓 AES-256 Decryption 
            decrypted_state = decrypt_data(encrypted_state)
            return json.loads(decrypted_state)
        except Exception:
            # Fallback if old unencrypted data exists during development
            try:
                return json.loads(encrypted_state)
            except:
                return None
    return None

# Automatically initialize database when imported
init_db()

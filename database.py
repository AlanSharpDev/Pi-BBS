import sqlite3
import hashlib
import time
from config import config

def get_db():
    conn = sqlite3.connect(config["database_file"])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at REAL NOT NULL,
            last_login REAL,
            is_admin INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            timestamp REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS boards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            created_at REAL NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            board_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            content TEXT NOT NULL,
            parent_message_id INTEGER,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            FOREIGN KEY (board_id) REFERENCES boards(id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (parent_message_id) REFERENCES messages(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            size INTEGER NOT NULL,
            uploaded_at REAL NOT NULL,
            filepath TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, hash_password(password), time.time())
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user(username):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return user

def verify_password(username, password):
    user = get_user(username)
    if user and user["password_hash"] == hash_password(password):
        return True
    return False

def update_last_login(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET last_login = ? WHERE id = ?", (time.time(), user_id))
    conn.commit()
    conn.close()

def add_chat_message(user_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chat_messages (user_id, content, timestamp) VALUES (?, ?, ?)",
        (user_id, content, time.time())
    )
    conn.commit()
    conn.close()

def get_recent_chat_messages(limit=50):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.username, c.content, c.timestamp
        FROM chat_messages c
        JOIN users u ON c.user_id = u.id
        ORDER BY c.timestamp DESC
        LIMIT ?
    """, (limit,))
    messages = cursor.fetchall()
    conn.close()
    return reversed(messages)

def create_default_boards():
    boards = [
        ("General", "General discussion"),
        ("Events", "Conference and event information"),
        ("Help", "Help and support"),
    ]
    conn = get_db()
    cursor = conn.cursor()
    for name, desc in boards:
        try:
            cursor.execute(
                "INSERT INTO boards (name, description, created_at) VALUES (?, ?, ?)",
                (name, desc, time.time())
            )
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()

def get_boards():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM boards ORDER BY name")
    boards = cursor.fetchall()
    conn.close()
    return boards

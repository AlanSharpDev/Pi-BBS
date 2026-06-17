import time
import sqlite3
from database import get_db

class BoardManager:
    async def get_boards(self):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, description FROM boards ORDER BY name")
        boards = cursor.fetchall()
        conn.close()
        return boards

    async def get_threads(self, board_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT m.id, m.subject, m.user_id, u.username, m.created_at,
                   (SELECT COUNT(*) FROM messages WHERE parent_message_id = m.id) as reply_count
            FROM messages m
            JOIN users u ON m.user_id = u.id
            WHERE m.board_id = ? AND m.parent_message_id IS NULL
            ORDER BY m.created_at DESC
        """, (board_id,))
        threads = cursor.fetchall()
        conn.close()
        return threads

    async def get_thread(self, message_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT m.id, m.subject, m.content, m.user_id, u.username, m.created_at, m.board_id
            FROM messages m
            JOIN users u ON m.user_id = u.id
            WHERE m.id = ?
        """, (message_id,))
        message = cursor.fetchone()
        conn.close()
        return message

    async def get_replies(self, parent_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT m.id, m.content, m.user_id, u.username, m.created_at
            FROM messages m
            JOIN users u ON m.user_id = u.id
            WHERE m.parent_message_id = ?
            ORDER BY m.created_at ASC
        """, (parent_id,))
        replies = cursor.fetchall()
        conn.close()
        return replies

    async def create_thread(self, board_id, user_id, subject, content):
        conn = get_db()
        cursor = conn.cursor()
        try:
            now = time.time()
            cursor.execute("""
                INSERT INTO messages (board_id, user_id, subject, content, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (board_id, user_id, subject, content, now, now))
            conn.commit()
            message_id = cursor.lastrowid
            conn.close()
            return message_id
        except Exception as e:
            conn.close()
            return None

    async def create_reply(self, parent_id, user_id, content):
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT board_id FROM messages WHERE id = ?", (parent_id,))
            result = cursor.fetchone()
            if not result:
                conn.close()
                return None

            board_id = result[0]
            now = time.time()
            cursor.execute("""
                INSERT INTO messages (board_id, user_id, subject, content, parent_message_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (board_id, user_id, "RE: (auto)", content, parent_id, now, now))
            conn.commit()
            message_id = cursor.lastrowid
            conn.close()
            return message_id
        except Exception as e:
            conn.close()
            return None

    async def format_timestamp(self, timestamp):
        import time as time_module
        return time_module.strftime("%Y-%m-%d %H:%M", time_module.localtime(timestamp))

board_manager = BoardManager()

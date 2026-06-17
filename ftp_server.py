import asyncio
import os
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer
from config import config
from database import get_db

class FTPHandler(FTPHandler):
    def process_command(self, cmd, *args, **kwargs):
        if cmd == "PASS":
            self.logline(f"USER {self.username} authenticated")
        return super().process_command(cmd, *args, **kwargs)

class FTPServerManager:
    def __init__(self):
        self.ftp_dir = config.get("ftp_directory", "ftp_files")
        self.ftp_port = config.get("ftp_port", 21)
        self.ftp_host = config.get("ftp_host", "0.0.0.0")
        os.makedirs(self.ftp_dir, exist_ok=True)

    def get_users_from_db(self):
        """Load users from database for FTP authentication."""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT username, password_hash FROM users")
        users = cursor.fetchall()
        conn.close()
        return users

    def _serve_ftp(self):
        """Run FTP server (blocking)."""
        try:
            authorizer = DummyAuthorizer()

            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT username FROM users")
            users = cursor.fetchall()
            conn.close()

            for user in users:
                username = user["username"]
                authorizer.add_user(
                    username,
                    username,
                    self.ftp_dir,
                    perm="elradfmw"
                )

            authorizer.add_anonymous(self.ftp_dir, perm="elr")

            handler = FTPHandler
            handler.authorizer = authorizer
            handler.permit_foreign_addresses = True

            server = FTPServer((self.ftp_host, self.ftp_port), handler)
            print(f"[FTP] FTP server listening on {self.ftp_host}:{self.ftp_port}")
            server.serve_forever()
        except Exception as e:
            print(f"[FTP] Error: {e}")

    async def start(self):
        """Start FTP server in background thread."""
        print(f"[FTP] Starting FTP server on {self.ftp_host}:{self.ftp_port}")
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._serve_ftp)

ftp_manager = FTPServerManager()

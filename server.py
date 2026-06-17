import asyncio
import sys
from encoding import Encoder
from database import get_user
from auth import auth_manager
from chat import chat_manager
from board import board_manager
from files import file_manager

# Debug logging to file
def debug_log(msg):
    with open("debug.log", "a") as f:
        f.write(msg + "\n")
    sys.stdout.flush()

class ClientSession:
    def __init__(self, reader, writer, client_addr):
        self.reader = reader
        self.writer = writer
        self.client_addr = client_addr
        self.user = None
        self.platform = "ascii"
        self.encoder = Encoder("ascii")
        self.connected = True

    async def send(self, text):
        try:
            data = self.encoder.encode(text)
            self.writer.write(data)
            await self.writer.drain()
        except Exception as e:
            print(f"Error sending to {self.client_addr}: {e}")
            self.connected = False

    async def send_line(self, text):
        await self.send(text + "\r\n")

    async def recv(self, size=1024):
        try:
            data = await asyncio.wait_for(self.reader.readline(), timeout=600)
            if not data:
                self.connected = False
                return None

            # Log raw bytes received
            raw_hex = ' '.join(f'{b:02x}' for b in data)
            debug_log(f"[INPUT] {self.client_addr} platform={self.platform} raw_bytes={raw_hex}")

            text = self.encoder.decode(data)
            debug_log(f"[DECODED] '{text}' (after {self.platform} decoding)")

            return text.rstrip('\r\n')
        except asyncio.TimeoutError:
            self.connected = False
            return None
        except Exception as e:
            debug_log(f"Error receiving from {self.client_addr}: {e}")
            self.connected = False
            return None

    async def close(self):
        self.connected = False
        try:
            self.writer.close()
            await self.writer.wait_closed()
        except:
            pass

class TelnetServer:
    def __init__(self, host="0.0.0.0", port=23):
        self.host = host
        self.port = port
        self.active_sessions = {}

    async def handle_client(self, reader, writer):
        client_addr = writer.get_extra_info("peername")
        print(f"[CLIENT] New connection from {client_addr}")

        session = ClientSession(reader, writer, client_addr)
        self.active_sessions[client_addr] = session

        try:
            await self.login_flow(session)
            if session.user:
                await self.main_menu(session)
        except Exception as e:
            print(f"Error handling client {client_addr}: {e}")
        finally:
            await session.close()
            del self.active_sessions[client_addr]
            print(f"[CLIENT] Disconnected from {client_addr}")

    async def login_flow(self, session):
        await session.send_line("\r\n=== RETRO BBS ===\r\n")

        while not session.user:
            await session.send_line("1. Login")
            await session.send_line("2. Register")
            await session.send("Choice: ")

            choice = await session.recv()
            if not choice:
                return

            choice = choice.strip()

            if choice == "1":
                session.user = await self.login(session)
                if session.user:
                    await self.select_platform(session)
            elif choice == "2":
                success = await self.register(session)
                if success:
                    await session.send_line("Registration successful! Now logging in...")
                    session.user = await self.login(session)
                    if session.user:
                        await self.select_platform(session)

    async def login(self, session):
        await session.send_line("\r\n--- LOGIN ---")
        await session.send("Username: ")
        username = (await session.recv()).strip()
        if not username:
            return None

        await session.send("Password: ")
        password = (await session.recv()).strip()
        if not password:
            return None

        user = await auth_manager.login(username, password)
        if user:
            await session.send_line("Login successful!")
            return user
        else:
            await session.send_line("Invalid username or password.")
            return None

    async def register(self, session):
        await session.send_line("\r\n--- REGISTER ---")
        await session.send("Username: ")
        username = (await session.recv()).strip()
        if not username:
            return False

        await session.send("Password: ")
        password = (await session.recv()).strip()
        if not password:
            return False

        success, msg = await auth_manager.register(username, password)
        await session.send_line(msg)
        return success

    async def select_platform(self, session):
        await session.send_line("\r\nSelect your platform:")
        await session.send_line("1. C64 (PETSCII)")
        await session.send_line("2. Amiga (ISO-8859-1)")
        await session.send_line("3. Modern/Other (ASCII)")
        await session.send("Choice: ")

        choice = (await session.recv()).strip()
        if choice == "1":
            session.platform = "c64"
            session.encoder = Encoder("c64")
        elif choice == "2":
            session.platform = "amiga"
            session.encoder = Encoder("amiga")
        else:
            session.platform = "ascii"
            session.encoder = Encoder("ascii")

        await session.send_line(f"Platform set to: {session.platform}")

    async def main_menu(self, session):
        while session.connected:
            await session.send_line("\r\n=== MAIN MENU ===")
            await session.send_line("1. Chat")
            await session.send_line("2. Message Board")
            await session.send_line("3. Files (FTP)")
            await session.send_line("4. Profile")
            await session.send_line("5. Logout")
            await session.send("Choice: ")

            choice = (await session.recv())
            if not choice:
                break

            choice = choice.strip()

            if choice == "1":
                await self.chat_menu(session)
            elif choice == "2":
                await self.board_menu(session)
            elif choice == "3":
                await self.files_menu(session)
            elif choice == "4":
                await self.profile_menu(session)
            elif choice == "5":
                await session.send_line("Goodbye!")
                break
            else:
                await session.send_line("Invalid choice.")

    async def chat_menu(self, session):
        await session.send_line("\r\n=== CHAT ===")
        await session.send_line("Type /help for commands, /quit to exit")

        await chat_manager.join_chat(session.user["id"], session.user["username"], session)

        try:
            while session.connected:
                await session.send("> ")
                input_line = await session.recv()
                if not input_line:
                    break

                input_line = input_line.strip()
                if not input_line:
                    continue

                if input_line.startswith("/"):
                    await self.handle_chat_command(session, input_line)
                else:
                    await chat_manager.broadcast(
                        input_line,
                        user_id=session.user["id"],
                        username=session.user["username"]
                    )
        finally:
            await chat_manager.leave_chat(session.user["id"])

    async def handle_chat_command(self, session, command):
        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()

        if cmd == "/quit":
            return

        elif cmd == "/users":
            users = await chat_manager.get_active_users()
            await session.send_line("\r\nActive users:")
            for user in users:
                await session.send_line(f"  - {user}")
            await session.send_line("")

        elif cmd == "/history":
            limit = 20
            if len(parts) > 1 and parts[1].isdigit():
                limit = int(parts[1])

            history = await chat_manager.get_message_history(limit)
            await session.send_line("\r\nRecent messages:")
            for msg in history:
                if msg["system"]:
                    await session.send_line(f"  {msg['content']}")
                else:
                    await session.send_line(f"  [{msg['username']}]: {msg['content']}")
            await session.send_line("")

        elif cmd == "/help":
            await session.send_line("\r\nChat Commands:")
            await session.send_line("  /users       - Show active users")
            await session.send_line("  /history [n] - Show last n messages (default 20)")
            await session.send_line("  /help        - Show this help")
            await session.send_line("  /quit        - Exit chat")
            await session.send_line("")

        else:
            await session.send_line("Unknown command. Type /help for available commands.")

    async def board_menu(self, session):
        while session.connected:
            await session.send_line("\r\n=== MESSAGE BOARD ===")

            boards = await board_manager.get_boards()
            for i, board in enumerate(boards, 1):
                await session.send_line(f"{i}. {board['name']}")
            await session.send_line(f"{len(boards) + 1}. Back to Main Menu")
            await session.send("Choice: ")

            choice = (await session.recv()).strip()
            if not choice:
                continue

            if choice == str(len(boards) + 1):
                break

            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(boards):
                    await self.board_threads_menu(session, boards[idx])
                else:
                    await session.send_line("Invalid choice.")
            else:
                await session.send_line("Invalid choice.")

    async def board_threads_menu(self, session, board):
        while session.connected:
            await session.send_line(f"\r\n=== {board['name']} ===")

            threads = await board_manager.get_threads(board["id"])
            if not threads:
                await session.send_line("No threads yet.")
                await session.send_line("1. Create New Thread")
                await session.send_line("2. Back")
                await session.send("Choice: ")
                choice = (await session.recv()).strip()
                if choice == "1":
                    await self.create_thread_menu(session, board)
                else:
                    break
                continue

            for i, thread in enumerate(threads, 1):
                reply_count = thread["reply_count"]
                date = await board_manager.format_timestamp(thread["created_at"])
                await session.send_line(
                    f"{i}. {thread['subject'][:40]} ({reply_count} replies) by {thread['username']} on {date}"
                )

            await session.send_line(f"{len(threads) + 1}. Create New Thread")
            await session.send_line(f"{len(threads) + 2}. Back")
            await session.send("Choice: ")

            choice = (await session.recv()).strip()
            if not choice:
                continue

            if choice == str(len(threads) + 2):
                break

            if choice == str(len(threads) + 1):
                await self.create_thread_menu(session, board)
            elif choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(threads):
                    await self.view_thread_menu(session, threads[idx]["id"])
                else:
                    await session.send_line("Invalid choice.")
            else:
                await session.send_line("Invalid choice.")

    async def view_thread_menu(self, session, message_id):
        thread = await board_manager.get_thread(message_id)
        if not thread:
            await session.send_line("Thread not found.")
            return

        await session.send_line(f"\r\n=== {thread['subject']} ===")
        date = await board_manager.format_timestamp(thread["created_at"])
        await session.send_line(f"by {thread['username']} on {date}\r\n")
        await session.send_line(thread["content"])

        replies = await board_manager.get_replies(message_id)
        if replies:
            await session.send_line("\r\n--- Replies ---")
            for reply in replies:
                date = await board_manager.format_timestamp(reply["created_at"])
                await session.send_line(f"\n[{reply['username']} on {date}]")
                await session.send_line(reply["content"])

        await session.send_line("\r\n1. Reply to this thread")
        await session.send_line("2. Back")
        await session.send("Choice: ")

        choice = (await session.recv()).strip()
        if choice == "1":
            await self.reply_thread_menu(session, message_id)

    async def create_thread_menu(self, session, board):
        await session.send_line(f"\r\n--- Create New Thread in {board['name']} ---")
        await session.send("Subject: ")
        subject = (await session.recv()).strip()
        if not subject:
            await session.send_line("Thread creation cancelled.")
            return

        await session.send_line("Content (type . on a line by itself to finish):")
        content_lines = []
        while True:
            line = await session.recv()
            if not line:
                break
            line = line.rstrip()
            if line == ".":
                break
            content_lines.append(line)

        content = "\n".join(content_lines)
        if not content.strip():
            await session.send_line("Empty content. Thread creation cancelled.")
            return

        message_id = await board_manager.create_thread(
            board["id"], session.user["id"], subject, content
        )

        if message_id:
            await session.send_line("Thread created successfully!")
        else:
            await session.send_line("Error creating thread.")

    async def reply_thread_menu(self, session, parent_id):
        await session.send_line("\r\n--- Reply to Thread ---")
        await session.send_line("Content (type . on a line by itself to finish):")
        content_lines = []
        while True:
            line = await session.recv()
            if not line:
                break
            line = line.rstrip()
            if line == ".":
                break
            content_lines.append(line)

        content = "\n".join(content_lines)
        if not content.strip():
            await session.send_line("Empty content. Reply cancelled.")
            return

        message_id = await board_manager.create_reply(
            parent_id, session.user["id"], content
        )

        if message_id:
            await session.send_line("Reply posted successfully!")
        else:
            await session.send_line("Error posting reply.")

    async def profile_menu(self, session):
        await session.send_line("\r\n=== PROFILE ===")
        await session.send_line(f"Username: {session.user['username']}")
        await session.send_line(f"Platform: {session.platform}")

    async def files_menu(self, session):
        await session.send_line("\r\n=== FILES ===")

        files = await file_manager.get_files()
        if not files:
            await session.send_line("No files available.")
            return

        await session.send_line(f"Available files: ({len(files)} total)\r\n")
        for i, file_info in enumerate(files, 1):
            size_str = await file_manager.format_size(file_info["size"])
            date_str = await file_manager.format_timestamp(file_info["modified"])
            await session.send_line(
                f"{i}. {file_info['name']:<40} {size_str:>10}  {date_str}"
            )

        await session.send_line(f"\n{len(files) + 1}. Back")
        await session.send("Choice: ")

        choice = (await session.recv()).strip()
        if not choice:
            return

        if choice == str(len(files) + 1):
            return

        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(files):
                await self.download_file_menu(session, files[idx])
            else:
                await session.send_line("Invalid choice.")

    async def download_file_menu(self, session, file_info):
        await session.send_line(f"\r\n=== {file_info['name']} ===")
        size_str = await file_manager.format_size(file_info["size"])
        date_str = await file_manager.format_timestamp(file_info["modified"])
        await session.send_line(f"Size: {size_str}")
        await session.send_line(f"Modified: {date_str}")
        await session.send_line("\r\n1. Download via FTP (connect to FTP server)")
        await session.send_line("2. Download as ASCII (text preview)")
        await session.send_line("3. Back")
        await session.send("Choice: ")

        choice = (await session.recv()).strip()

        if choice == "1":
            await session.send_line("\r\nTo download this file, connect via FTP:")
            await session.send_line(f"  FTP Server: <your_bbs_ip>")
            await session.send_line(f"  Port: 21")
            await session.send_line(f"  Username: {session.user['username']}")
            await session.send_line(f"  Filename: {file_info['name']}")

        elif choice == "2":
            await self.ascii_download(session, file_info)

    async def ascii_download(self, session, file_info):
        content = await file_manager.get_file_content(file_info["name"])
        if not content:
            await session.send_line("Error reading file.")
            return

        await session.send_line(f"\r\n--- {file_info['name']} (ASCII preview) ---\r\n")

        try:
            text = content.decode("utf-8", errors="replace")
            for line in text.split("\n"):
                await session.send_line(line.rstrip())
        except Exception as e:
            await session.send_line(f"Error displaying file: {e}")

        await session.send_line("\r\n--- End of file ---")

    async def start(self):
        server = await asyncio.start_server(
            self.handle_client, self.host, self.port
        )
        addr = server.sockets[0].getsockname()
        print(f"[SERVER] Telnet server listening on {addr[0]}:{addr[1]}")
        async with server:
            await server.serve_forever()

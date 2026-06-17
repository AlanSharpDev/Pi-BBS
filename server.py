import asyncio
from encoding import Encoder
from database import get_user
from auth import auth_manager
from chat import chat_manager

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
            data = await asyncio.wait_for(self.reader.read(size), timeout=600)
            if not data:
                self.connected = False
                return None
            return self.encoder.decode(data)
        except asyncio.TimeoutError:
            self.connected = False
            return None
        except Exception as e:
            print(f"Error receiving from {self.client_addr}: {e}")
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
                await session.send_line("FTP feature not yet implemented.")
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
        await session.send_line("\r\n=== MESSAGE BOARD ===")
        await session.send_line("(Feature not yet implemented)")

    async def profile_menu(self, session):
        await session.send_line("\r\n=== PROFILE ===")
        await session.send_line(f"Username: {session.user['username']}")
        await session.send_line(f"Platform: {session.platform}")

    async def start(self):
        server = await asyncio.start_server(
            self.handle_client, self.host, self.port
        )
        addr = server.sockets[0].getsockname()
        print(f"[SERVER] Telnet server listening on {addr[0]}:{addr[1]}")
        async with server:
            await server.serve_forever()

import asyncio
import time
from collections import deque
from database import add_chat_message

class ChatManager:
    def __init__(self, max_history=100):
        self.active_users = {}
        self.message_history = deque(maxlen=max_history)
        self.broadcast_queue = asyncio.Queue()
        self.lock = asyncio.Lock()

    async def join_chat(self, user_id, username, session):
        async with self.lock:
            self.active_users[user_id] = {
                "username": username,
                "session": session,
                "joined_at": time.time(),
            }

        await self.broadcast(
            f"*** {username} has joined the chat ***",
            system=True
        )

    async def leave_chat(self, user_id):
        async with self.lock:
            if user_id in self.active_users:
                username = self.active_users[user_id]["username"]
                del self.active_users[user_id]
                await self.broadcast(
                    f"*** {username} has left the chat ***",
                    system=True
                )

    async def broadcast(self, message, user_id=None, username=None, system=False):
        timestamp = time.time()

        if system:
            display_msg = message
        else:
            display_msg = f"[{username}]: {message}"

        self.message_history.append({
            "user_id": user_id,
            "username": username,
            "content": message,
            "timestamp": timestamp,
            "system": system,
        })

        if user_id is not None:
            add_chat_message(user_id, message)

        async with self.lock:
            for user_info in self.active_users.values():
                session = user_info["session"]
                if session.connected:
                    try:
                        await session.send_line(display_msg)
                    except:
                        pass

    async def get_active_users(self):
        async with self.lock:
            return [
                info["username"]
                for info in self.active_users.values()
            ]

    async def get_message_history(self, limit=50):
        return list(self.message_history)[-limit:]

chat_manager = ChatManager()

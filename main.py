#!/usr/bin/env python3
import asyncio
import sys
from database import init_db, create_default_boards
from server import TelnetServer
from config import config

async def main():
    print("[INIT] Initializing BBS...")
    init_db()
    create_default_boards()
    print("[INIT] Database initialized.")

    port = config.get("telnet_port", 23)
    host = config.get("telnet_host", "0.0.0.0")

    server = TelnetServer(host=host, port=port)
    try:
        await server.start()
    except KeyboardInterrupt:
        print("\n[SHUTDOWN] Shutting down...")
        sys.exit(0)
    except Exception as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())

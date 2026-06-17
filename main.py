#!/usr/bin/env python3
import asyncio
import sys
import threading
from database import init_db, create_default_boards
from server import TelnetServer
from ftp_server import ftp_manager
from config import config

async def main():
    print("[INIT] Initializing BBS...")
    init_db()
    create_default_boards()
    print("[INIT] Database initialized.")

    telnet_port = config.get("telnet_port", 23)
    telnet_host = config.get("telnet_host", "0.0.0.0")

    telnet_server = TelnetServer(host=telnet_host, port=telnet_port)

    ftp_thread = threading.Thread(target=ftp_manager._serve_ftp, daemon=True)
    ftp_thread.start()

    try:
        await telnet_server.start()
    except KeyboardInterrupt:
        print("\n[SHUTDOWN] Shutting down...")
        sys.exit(0)
    except Exception as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())

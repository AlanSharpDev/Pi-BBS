#!/usr/bin/env python3
import asyncio
import sys
import threading
from database import init_db, create_default_boards
from server import TelnetServer
from ftp_server import ftp_manager
from config import config

async def main():
    print("[INIT] Initializing BBS...", flush=True)
    init_db()
    print("[INIT] DB init done", flush=True)
    create_default_boards()
    print("[INIT] Database initialized.", flush=True)

    print("[INIT] Getting config...", flush=True)
    telnet_port = config.get("telnet_port", 23)
    telnet_host = config.get("telnet_host", "0.0.0.0")
    print(f"[INIT] Config: telnet {telnet_host}:{telnet_port}", flush=True)

    telnet_server = TelnetServer(host=telnet_host, port=telnet_port)
    print("[INIT] Telnet server created", flush=True)

    print("[INIT] Starting FTP thread...", flush=True)
    ftp_thread = threading.Thread(target=ftp_manager._serve_ftp, daemon=True)
    print("[INIT] Thread object created", flush=True)
    ftp_thread.start()
    print("[INIT] FTP thread started, starting telnet server...", flush=True)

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

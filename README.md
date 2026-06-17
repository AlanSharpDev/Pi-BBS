# Portable BBS Server

A lightweight, custom-built BBS (Bulletin Board System) server for Raspberry Pi Zero W. Supports Commodore 64, Amiga, and modern telnet clients.

## Project Structure

- `main.py` - Application entry point
- `server.py` - Telnet server and connection handling
- `auth.py` - User authentication (login/register)
- `database.py` - SQLite database and models
- `encoding.py` - Character encoding translation (PETSCII, ISO-8859-1, ASCII)
- `config.py` - Configuration management
- `REQUIREMENTS.md` - Full project requirements

## Setup

```bash
pip install -r requirements.txt
python main.py
```

The telnet server will start on port 23 (configurable in `config.py`).

Connect with any telnet client:
```bash
telnet localhost 23
```

## Features (Phase 1 - Complete)

- ✅ Telnet server with async connection handling
- ✅ User login and registration
- ✅ Platform selection (C64 PETSCII, Amiga ISO-8859-1, ASCII)
- ✅ Main menu navigation
- ✅ User profile viewing
- ✅ SQLite database

## In Development

- Chat system (Phase 2)
- Message board (Phase 3)
- FTP server (Phase 4)
- Configuration and deployment (Phase 5)

## Configuration

Edit `bbs_config.json` to configure:
- Telnet port (default: 23)
- FTP port (default: 21)
- Max connections
- Database file
- Admin credentials

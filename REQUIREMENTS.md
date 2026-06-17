# Portable BBS Server - Project Requirements

## Project Overview

A lightweight, custom-built BBS (Bulletin Board System) server designed to run on a Raspberry Pi Zero W. The system will broadcast a WiFi hotspot and allow retro computers (Commodore 64, Amiga, and other systems) and modern clients to connect via telnet. The system is designed to be portable and suitable for deployment at conferences, retro computing events, and gatherings.

---

## Functional Requirements

### 1. User Authentication & Management
- **User Registration**: New users can create accounts with username and password
- **User Login**: Users authenticate with credentials before accessing BBS
- **Platform Selection**: Upon login, user specifies their platform (C64, Amiga, or Other) to determine character encoding
- **User Profiles**: Store basic user info (username, password hash, join date, last login)
- **Session Management**: Track active connections and maintain per-session state (including selected platform/encoding)

### 2. Chat System
- **Public Chat**: Real-time messaging visible to all connected users
- **User Presence**: Display list of currently connected users
- **Message History**: Store recent chat messages (last 50-100 messages)
- **Simple Commands**: `/users`, `/history`, `/quit` style commands

### 3. Message Board
- **Boards/Categories**: Organize messages into topics (e.g., "General", "Events", "Help")
- **Post Creation**: Users can create new message threads
- **Thread Replies**: Users can reply to existing threads
- **Message Storage**: Persist all messages with metadata (author, timestamp, content)
- **Message Listing**: Display threads with subject, author, date, reply count
- **Message Viewing**: Display full thread with all replies

### 4. File Transfer (Basic FTP)
- **FTP Server**: Run alongside telnet server
- **Upload**: Users can upload files to designated directory
- **Download**: Users can list and download available files
- **Directory Listing**: Browse files with sizes and dates
- **File Permissions**: Basic separation of user/shared directories

### 5. Main Menu & Navigation
- **Main Menu**: Clear text-based menu after login showing options for Chat, Board, FTP, Profile, Logout
- **Navigation**: Simple numeric or letter-based commands to access features
- **Help/Info**: Display system info and command help

---

## Non-Functional Requirements

### Performance & Resource Constraints
- **Target Device**: Raspberry Pi Zero W (512MB RAM, single-core ARM processor)
- **Concurrent Connections**: Support minimum 5-10 simultaneous telnet connections
- **Memory Footprint**: Keep total application memory under 100MB
- **Startup Time**: System should be ready to accept connections within 10 seconds of boot
- **Response Time**: User commands should respond within 500ms

### Storage
- **User Database**: SQLite or file-based JSON (no external database servers)
- **Message Storage**: Local filesystem storage with SQLite metadata
- **File Uploads**: Stored on Pi's filesystem (8GB+ SD card typical)
- **Data Persistence**: All data survives application restart

### Network & Protocol
- **Telnet Protocol**: Support standard telnet (port 23, or configurable) compatible with C64, Amiga, and modern telnet clients
- **FTP Protocol**: Standard FTP protocol (port 21, or configurable)
- **Character Encoding**: Support multiple encodings based on user's selected platform:
  - **PETSCII** (Commodore 64): Full PETSCII character set with proper translation
  - **ISO/IEC 8859-1** (Amiga): Latin-1 character encoding
  - **ASCII** (Modern clients and fallback): Standard ASCII
- **Line Endings**: Handle both CRLF (Windows/Telnet) and LF (Unix)
- **Connection Handling**: Graceful handling of dropped connections, timeouts
- **Retro Computer Compatibility**: Ensure telnet server works reliably with low-bandwidth, older implementations

### Portability & Deployment
- **No External Dependencies**: Don't require internet/cloud services
- **Standalone**: Can run on isolated WiFi hotspot with no upstream internet
- **Shutdown/Startup**: Can be quickly shut down and moved between locations
- **Configuration**: Simple config file (JSON/INI) for ports, paths, admin settings

---

## Technical Requirements

### Technology Stack
- **Language**: Python 3.7+
- **Async Framework**: asyncio (standard library)
- **Database**: SQLite3 (standard library)
- **FTP**: pyftpdlib library (lightweight, pure Python)
- **Operating System**: Linux (Raspberry Pi OS Lite)

### Architecture
- **Main Server**: Single Python process handling telnet connections
- **Connection Model**: One async task per connected client
- **FTP Server**: Separate service (can run in same process or separate)
- **State Management**: Per-connection state machine (login → menu → feature)

### System Components
1. **Telnet Server**: Accepts connections on port 23 (or configurable)
2. **Authentication Module**: User login, password hashing, session tokens
3. **Menu System**: Main menu navigation, command routing
4. **Chat Engine**: In-memory message queue + database persistence
5. **Message Board Engine**: Thread creation, replies, persistence
6. **FTP Server**: File upload/download, directory listing
7. **Data Models**: User, Message, Board, File records
8. **Configuration**: Settings for ports, paths, limits, admin settings

---

## Data Models

### User
```
- username (string, unique)
- password_hash (string, bcrypt or argon2)
- created_at (timestamp)
- last_login (timestamp)
- is_admin (boolean)
```

### ChatMessage
```
- id (integer, primary key)
- user_id (foreign key)
- content (text)
- timestamp (datetime)
```

### Board
```
- id (integer, primary key)
- name (string, unique)
- description (text)
- created_at (datetime)
```

### Message (Message Board Post)
```
- id (integer, primary key)
- board_id (foreign key)
- user_id (foreign key)
- subject (string)
- content (text)
- parent_message_id (nullable, for replies)
- created_at (datetime)
- updated_at (datetime)
```

### File
```
- id (integer, primary key)
- filename (string)
- user_id (foreign key, who uploaded)
- size (integer, bytes)
- uploaded_at (datetime)
- filepath (string, on disk)
```

---

## Scope: In vs. Out

### In Scope
- Telnet-based BBS with text interface
- Compatible with retro computers: Commodore 64 (PETSCII), Amiga (ISO/IEC 8859-1), and other ASCII-compatible telnet clients
- User selects platform at login to determine character encoding for their session
- User authentication and session management
- Public chat with user list
- Simple message board (topics/threads/replies)
- Basic FTP file transfer
- Local SQLite storage
- Simple configuration system
- Runs on Raspberry Pi Zero W

### Out of Scope
- Web-based interface (telnet/FTP only)
- User-to-user private messaging
- Email integration
- Door games or external programs
- User groups/permissions beyond admin/user
- ANSI art support (ASCII only)
- Multi-node federation
- Backup/restore automation
- User quotas or advanced file management

---

## Success Criteria

1. ✅ System runs stably on Raspberry Pi Zero W for 4+ hours
2. ✅ 5+ concurrent telnet connections can be maintained
3. ✅ Users can register, login, and browse main menu
4. ✅ Chat messages are visible to all connected users in real-time
5. ✅ Users can create and reply to message board threads
6. ✅ Files can be uploaded and downloaded via FTP
7. ✅ System starts cleanly after reboot
8. ✅ Can be deployed as WiFi hotspot at a conference with no internet
9. ✅ All data persists across restarts
10. ✅ System remains responsive with latency <500ms for normal operations

---

## Deployment & Portability Requirements

### Raspberry Pi Zero W Setup
- Runs Raspberry Pi OS Lite (minimal, headless)
- WiFi hotspot via hostapd + dnsmasq (configured separately)
- Starts BBS server on boot via systemd service or startup script
- Can be powered by USB power bank for portability

### Deployment at Events
- Network name (SSID) and password configurable
- Quick startup (< 1 minute from power-on to accepting connections)
- Can be monitored/debugged via SSH or serial console
- No external network dependency

### Configuration
- Config file specifies:
  - Telnet port (default 23)
  - FTP port (default 21)
  - Max connections
  - Data directory paths
  - Admin credentials (for initial setup)

---

## Development Phases

### Phase 1: Core Infrastructure
- Telnet server and connection handling
- User authentication and login system
- Main menu navigation

### Phase 2: Chat System
- Real-time public chat
- User presence/listing
- Message storage and history

### Phase 3: Message Board
- Board creation and organization
- Thread/message creation and replies
- Persistence and retrieval

### Phase 4: FTP Server
- Basic file upload/download
- Directory listing
- File permissions

### Phase 5: Polish & Deployment
- Configuration system
- Startup scripts and systemd service
- Testing and hardening
- Documentation and README

---

## Environment & Tools

- **Development**: Python 3 with asyncio
- **Database**: SQLite3
- **Testing**: pytest for unit tests, manual telnet client for integration tests
- **Deployment**: systemd service file for auto-start on Raspberry Pi
- **Version Control**: Git (optional but recommended)

---

## Notes

- Prioritize simplicity and resource efficiency over advanced features
- ASCII-only text interface for broad compatibility with retro systems
- No external API calls or internet dependencies required
- Graceful degradation: if one feature has issues, others should still work
- Focus on reliable core functionality before optimization

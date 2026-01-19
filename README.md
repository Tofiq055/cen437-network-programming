# CEN437 Network Programming Projects

**Tofig Valiyev** | Çukurova University | 2025-2026 Fall

This repository contains my network programming projects from CEN437 course. Each project demonstrates different aspects of socket programming, protocol design, and network application development.

![Course Grade](course-grade.png)

---

## 📁 Projects Overview

| Project | Description | Technologies |
|---------|-------------|--------------|
| [**Project 01**](project-01-network-tools/) | Integrated Network Tools Menu | Python, Sockets, NTP |
| [**Project 02**](project-02-chat-system/) | Multi-User Chat System | Python, TCP, WebSockets |
| [**Project 03**](project-03-network-toolkit/) | Modular Network Toolkit + Game | Python, Tkinter, Flask |
| [**Project 04**](project-04-transport-protocol/) | Custom Transport Protocol | Python, Raw Sockets, AES-GCM |

---

## 🔧 Project 01: Network Tools Menu

An integrated command-line application combining multiple network utilities:

- **Machine Information**: Display hostname, IP addresses, and network interfaces
- **Echo Server/Client**: TCP echo test with configurable settings
- **SNTP Time Check**: Synchronize with NTP servers
- **Chat Module**: Basic chat functionality with logging
- **Socket Configuration**: Adjust port, timeout, buffer settings

```bash
cd project-01-network-tools
python integrated_app.py
```

---

## 💬 Project 02: Chat System

A full-featured multi-user chat system with relay support:

- **Real-time messaging** with unique usernames
- **Private messages** (`!private <user> <msg>`)
- **Relay/Proxy server** that prefixes names with `*`
- **Web interface** for live chat log viewing
- **Rate limiting** to prevent spam

```bash
cd project-02-chat-system
pip install -r requirements.txt
python chat_server.py
# In another terminal:
python chat_client.py --name YourName
```

---

## 🛠️ Project 03: Network Toolkit

A comprehensive toolkit split into three parts:

### Part A: Modular Toolkit (GUI)
- Port Scanner with service detection
- Device Scanner for local network
- File Transfer (server/client)
- Web Crawler
- Wikipedia Fetcher
- Broadcast messaging

### Part B: Multiplayer Tic-Tac-Toe
- Custom JSON-based protocol
- Real-time game state sync
- Rematch functionality

### Part Web: Flask Application
- Web-based interface for network tools

```bash
cd project-03-network-toolkit/Part\ A
python main_toolkit.py
```

---

## 🔐 Project 04: Custom Transport Protocol

The most advanced project - a complete transport layer implementation:

### Features
- **Custom 10-byte header** with sequence numbers, checksums
- **Stop-and-Wait ARQ** for reliable delivery
- **AES-GCM 256-bit encryption** for secure mode
- **HTTPS obfuscation** using Flask tunneling

### Modes
| Mode | Transport | Encryption |
|------|-----------|------------|
| 1 | Raw Socket (Proto 253) | None |
| 2 | Raw Socket | AES-GCM |
| 3 | HTTPS | None |
| 4 | HTTPS | AES-GCM |

```bash
cd project-04-transport-protocol
pip install -r requirements.txt
# Terminal 1:
python server.py --mode 3 --verbose
# Terminal 2:
python client.py --mode 3 --verbose
```

> **Note**: Modes 1-2 require administrator privileges for raw sockets.

---

## 📚 What I Learned

Through these projects, I gained hands-on experience with:

- **Socket Programming**: TCP/UDP, raw sockets, IP protocol handling
- **Protocol Design**: Creating custom headers, framing, state machines
- **Reliability**: Implementing ARQ, checksums, retransmission
- **Security**: Encryption (AES-GCM), TLS/HTTPS integration
- **Concurrency**: Threading, async I/O, background processes
- **GUI Development**: Tkinter for cross-platform interfaces

---

## 🛡️ License

MIT License - Feel free to use these projects for learning purposes.

---

## Information

- **Student ID**: 2020555303
- **Course**: CEN437 - Network Programming
- **Instructor**: Dr. Öğr. Üyesi Sedat Bilgili
- **University**: Çukurova Üniversitesi

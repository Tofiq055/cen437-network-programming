# CEN437 Project 04 - Custom Transport & Secure Application Protocol

**Student:** TOFIG VALIYEV  
**Student ID:** 2020555303  
**Section:** A  
**Date:** January 2026

---

## Project Overview

This project implements a custom transport layer protocol and a secure application-layer protocol for client-server messaging. The system supports 4 different modes and carries packets over HTTPS in obfuscation modes.

### Key Features
- **Custom Transport Protocol:** Raw socket with 10-byte header, Stop-and-Wait ARQ
- **Reliable Data Transfer:** Timeout, retransmission, sequence numbers, ACKs
- **Security:** AES-GCM 256-bit encryption
- **HTTPS Obfuscation:** Flask-based HTTPS tunneling for OBFS modes
- **Clean API:** `tp_send()` / `tp_recv()` - application layer never sees raw sockets

---

## File Structure

```
project04's files/
├── transport/           # Transport protocol module
│   ├── protocol.py      # 10-byte header, checksum
│   └── reliable.py      # Stop-and-Wait ARQ, tp_send/tp_recv
├── application/         # Application protocol module
│   ├── protocol.py      # Message types (HELLO, MSG, etc.)
│   └── security.py      # AES-GCM, XOR, Base64
├── https_carrier.py     # Carrier layer (Raw Socket + HTTPS)
├── client.py            # Client program
├── server.py            # Server program
├── tests/               # Unit tests (18 tests)
├── cert.pem             # Self-signed SSL certificate
├── key.pem              # SSL private key
├── requirements.txt     # Python dependencies
└── *.md                 # Documentation files
```

---

## Supported Modes

| Mode | Transport | Encryption | Description |
|------|-----------|------------|-------------|
| 1 - Default | Raw Socket (Proto 253) | None | Basic messaging |
| 2 - Secure | Raw Socket (Proto 253) | AES-GCM | Encrypted messaging |
| 3 - OBFS | **HTTPS** (Port 5000) | None | TLS traffic obfuscation |
| 4 - Secure OBFS | **HTTPS** (Port 5000) | AES-GCM | TLS + AES encryption |

> **Not:** OBFS modları varsayılan olarak HTTPS kullanır. Test için `--no-ssl` ile HTTP kullanılabilir.

---

## Quick Start

### 1. Environment Setup
```powershell
cd "project04's files"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run OBFS Mode (Mode 3 - HTTPS)

**Terminal 1 - Server:**
```powershell
python server.py --mode 3 --verbose
# Uses HTTPS with self-signed certificate (adhoc)
```

**Terminal 2 - Client:**
```powershell
python client.py --mode 3 --verbose
# Connects via HTTPS
```

### 3. HTTP Test Mode (Development)
```powershell
python server.py --mode 3 --no-ssl --verbose
python client.py --mode 3 --no-ssl --verbose
```

### 3. Run Raw Socket Mode (Modes 1-2 - Requires Admin)
- Open PowerShell **as Administrator**
- Follow same steps but select mode 1 or 2

---

## Running Tests

```powershell
python -m pytest tests/ -v
```

Expected output: **16 tests passed**

---

## Architecture Diagram

```
+---------------------------+
|    Application Layer      |  client.py / server.py
|    (app_protocol.py)      |  HELLO, MSG, ERROR messages
+---------------------------+
            |
            v
+---------------------------+
|    Transport Layer        |  transport.py
|    (protocol.py)          |  tp_send(), tp_recv() API
|    Stop-and-Wait ARQ      |  Seq/Ack, Timeout, Retransmit
+---------------------------+
            |
            v
+---------------------------+
|    Carrier Layer          |  carrier.py
|    - RawSocketCarrier     |  IP Protocol 253 (Modes 1-2)
|    - HttpCarrierClient    |  HTTPS Tunneling (Modes 3-4)
+---------------------------+
```

---

## Technical Details

### Transport Protocol Header (10 bytes)

| Offset | Field | Size | Description |
|--------|-------|------|-------------|
| 0 | Version | 1 byte | Protocol version (1) |
| 1 | Flags | 1 byte | `0x01`=DATA, `0x02`=ACK, `0x04`=CONTROL |
| 2 | Sequence | 1 byte | Packet sequence number (0-255) |
| 3 | Ack Number | 1 byte | Acknowledged packet number |
| 4-5 | Length | 2 bytes | Payload length |
| 6-7 | Checksum | 2 bytes | 16-bit checksum |
| 8-9 | Reserved | 2 bytes | Future use |

### Reliability Mechanism (Stop-and-Wait ARQ)
1. Sender sends packet with Seq=N, starts timer
2. Receiver validates checksum, sends ACK with Ack=N
3. Timeout (2 sec): Retransmit up to 3 times
4. Duplicate detection: Same seq → Send ACK but discard data

### Encryption (Secure Modes)
- **Algorithm:** AES-GCM 256-bit
- **Key:** Pre-shared key (32 bytes)
- **Nonce:** Random 12 bytes per packet
- **Pipeline:** Plaintext → AES Encrypt → Transport

---

## Professor's Notes Compliance

| Requirement | Implementation |
|-------------|----------------|
| Raw Socket with proto 253/254 | ✅ `PROTO = 253` in carrier.py |
| IP Header stripping | ✅ IHL extraction in `RawSocketCarrier.recv()` |
| Message Type field | ✅ FLAGS: DATA/ACK/CONTROL |
| struct for fixed-size headers | ✅ `struct.pack("!BBBBHHH", ...)` |
| Big-Endian (`!`) | ✅ Network byte order used |
| Timeout & Retransmission | ✅ 2 sec timeout, 3 retries |
| Sequence Number tracking | ✅ 0-255 with wrapping |

---

## Dependencies

```
requests==2.31.0
flask==3.0.0
cryptography==41.0.7
pytest==7.4.3
```

---

## License

This project is for educational purposes only (CEN437 Course).

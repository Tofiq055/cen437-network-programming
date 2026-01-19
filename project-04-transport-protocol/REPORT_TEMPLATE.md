# CEN437 Project 04 Report

**Student:** TOFIG VALIYEV  
**Student ID:** 2020555303  
**Section:** A  
**Date:** January 2026

---

## 1. System Overview & Architecture

### 1.1 Overview

Bu proje, özel bir transport katmanı protokolü ve güvenli uygulama protokolü içerir. Stop-and-Wait ARQ ile güvenilir veri transferi sağlayan sistem, 4 farklı modda çalışabilir:

| Mod | Transport | Şifreleme | Açıklama |
|-----|-----------|-----------|----------|
| Default | Raw Socket (Proto 253) | Yok | Temel mesajlaşma |
| Secure | Raw Socket (Proto 253) | AES-GCM | Şifreli mesajlaşma |
| OBFS | **HTTPS** (Port 5000) | Yok | TLS trafik gizleme |
| Secure OBFS | **HTTPS** (Port 5000) | AES-GCM | TLS + AES şifreleme |

### 1.2 Architecture Diagram

```
+---------------------------+
|    Application Layer      |  client.py / server.py
|    (app_protocol.py)      |  HELLO, MSG, ERROR, BYE mesajları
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
|    - RawSocketCarrier     |  IP Protocol 253 (Mode 1-2)
|    - HttpCarrierClient    |  HTTP Tunneling (Mode 3-4)
+---------------------------+
```

### 1.3 Data Flow

```
Client App                     Transport                    Carrier
    |                              |                           |
    |-- create_data_message() --> |                           |
    |                              |-- build_packet() ------> |
    |                              |   (add header,checksum)  |
    |                              |                           |-- send() -->
    |                              |                           |
    |                              |<-- recv() (ACK) ---------|
    |                              |-- parse_packet() ------> |
    |<-- return True --------------|                           |
```

---

## 2. Transport Protocol Specification

### 2.1 Header Format (10 Bytes)

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|    Version    |     Flags     |   Sequence    |   Ack Number  |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|            Length             |            Checksum           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|           Reserved            |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

| Offset | Field | Size | Description |
|--------|-------|------|-------------|
| 0 | Version | 1 Byte | Protokol versiyonu (şu an 1) |
| 1 | Flags | 1 Byte | `0x01`=DATA, `0x02`=ACK, `0x04`=CONTROL |
| 2 | Sequence | 1 Byte | Paket sıra numarası (0-255) |
| 3 | Ack Number | 1 Byte | Onaylanan paket numarası |
| 4-5 | Length | 2 Bytes | Payload uzunluğu |
| 6-7 | Checksum | 2 Bytes | 16-bit checksum |
| 8-9 | Reserved | 2 Bytes | İleride kullanım için |

**Struct Format:** `struct.pack("!BBBBHHH", ...)` - Network byte order (Big-Endian)

### 2.2 Reliability Mechanism (Stop-and-Wait ARQ)

1. **Gönderici:** Seq=N ile paket gönderir, timer başlatır (2 saniye)
2. **Alıcı:** Checksum kontrol eder, geçerliyse ACK (Ack=N) gönderir
3. **Timeout:** 2 saniye içinde ACK gelmezse tekrar gönder (max 3 deneme)
4. **Duplicate:** Aynı seq gelirse ACK tekrar gönderilir ama veri atlanır

```python
# transport.py - send_reliable()
for attempt in range(self.max_retries):  # 3 deneme
    self.carrier.send(packet, dest)
    start = time.time()
    while time.time() - start < self.timeout:  # 2 saniye
        recv_data, src_addr = self.carrier.recv()
        if (flags & FLAG_ACK) and ack == current_seq:
            return True  # Başarılı
    print(f"Timeout, deneme {attempt+1}/{self.max_retries}")
return False  # Başarısız
```

### 2.3 Error Detection (Checksum)

`calculate_checksum()` fonksiyonu payload byte'larını toplar (mod 65536).

```python
def calculate_checksum(data: bytes) -> int:
    total = 0
    for b in data:
        total += b
    return total & 0xFFFF  # 16-bit mask
```

Header'daki checksum ile eşleşmezse paket atılır ve ValueError fırlatılır.

### 2.4 Message Type (Request/Response Ayrımı)

Raw socket'te sonsuz döngü problemini çözmek için FLAGS kullanıyoruz:
- `FLAG_DATA = 0x01` - Normal veri paketi (Request)
- `FLAG_ACK = 0x02` - Onay paketi (Response)
- `FLAG_CONTROL = 0x04` - Kontrol mesajı

---

## 3. Application Protocol Specification

### 3.1 Message Types

| Tip | Değer | Açıklama |
|-----|-------|----------|
| MSG_HELLO | 1 | Bağlantı başlangıcı |
| MSG_HELLO_ACK | 2 | Bağlantı onay |
| MSG_MODE_SELECT | 3 | Mod seçimi |
| MSG_MODE_ACK | 4 | Mod onay |
| MSG_DATA | 5 | Normal mesaj |
| MSG_DATA_ACK | 6 | Mesaj alındı onay |
| MSG_ERROR | 7 | Hata bildirimi |
| MSG_BYE | 8 | Bağlantı sonlandırma |

### 3.2 Message Format (JSON)

```json
{
    "type": 5,
    "payload": "Merhaba Dünya",
    "extra": {}
}
```

### 3.3 State Machine

```
INIT --> HELLO_SENT --> CONNECTED --> MODE_SENT --> READY --> TERMINATED
  |          |              |             |           |           |
  | (HELLO)  | (HELLO_ACK)  | (MODE_SEL)  | (MODE_ACK)| (BYE)     |
```

**Not:** Demo kolaylığı için handshake bypass edilmiştir. Direkt READY durumuna geçilir.

---

## 4. Security Design (AES Encryption)

### 4.1 Algorithm

- **Algorithm:** AES-GCM (Galois/Counter Mode)
- **Key Size:** 256-bit (32 bytes)
- **Nonce:** 12 bytes, her paket için rastgele
- **Authentication:** GCM provides built-in authentication tag

### 4.2 Key Management

Pre-shared key kullanılmaktadır (demo amaçlı):
```python
self.key = b"0123456789abcdef0123456789abcdef"  # 32 bytes
```

Gerçek uygulamada key exchange (DH, ECDH) kullanılmalıdır.

### 4.3 Encryption Pipeline

```
Plaintext --> AES-GCM Encrypt --> [Optional XOR] --> [Optional Base64] --> Transport
```

```python
# security.py - SimpleAES.encrypt()
def encrypt(self, plaintext: bytes) -> bytes:
    nonce = os.urandom(12)  # Random 12 bytes
    ciphertext = self.aesgcm.encrypt(nonce, plaintext, None)
    return nonce + ciphertext  # Nonce prepended
```

### 4.4 Extra Credit Features

- **XOR Encoding:** `xor_encode(data, key=0x42)` - Basit obfuscation
- **Base64 Encoding:** ASCII-safe output
- **SecurityPipeline:** Tüm encoding'leri birleştiren sınıf

---

## 5. HTTPS Carrier & Obfuscation Design

### 5.1 Concept

OBFS modlarında, normal web trafiği gibi görünmek için transport paketlerini HTTP POST içine gömüyoruz.

### 5.2 Implementation

**Client (carrier.py - HttpCarrierClient):**
```python
response = self.session.post(self.server_url + "/data", data=packet)
# Response'da ACK döner
```

**Server (server.py - Flask):**
```python
@app.route('/data', methods=['POST'])
def handle_data():
    raw_packet = request.data
    # Parse packet, process, return ACK
    return ack_packet, 200
```

### 5.3 Endpoint Structure

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/data` | POST | Transport packet gönderme |
| `/health` | GET | Health check |

### 5.4 Packet Encapsulation

HTTP request body'sinde doğrudan binary transport paketi gönderilir:
```
POST /data HTTP/1.1
Content-Type: application/octet-stream

[10-byte header][encrypted payload]
```

---

## 6. Test Scenarios & Results

### 6.1 Unit Tests (16 tests)

```powershell
python -m pytest tests/ -v
```

**Results:** 16/16 PASSED

| Test File | Tests | Status |
|-----------|-------|--------|
| test_protocol.py | 6 | ✅ PASSED |
| test_security.py | 10 | ✅ PASSED |

### 6.2 Mode 3: OBFS (Şifresiz HTTPS)

**Test Adımları:**
1. Server başlat: `python server.py` → Mod 3
2. Client başlat: `python client.py` → Mod 3
3. Client'tan mesaj gönder: "Merhaba"
4. Server'da görülen: `[GELEN]: Merhaba`

**Sonuç:** ✅ BAŞARILI

### 6.3 Mode 4: Secure OBFS (Şifreli HTTPS)

Aynı test, mod 4 ile. Payload AES-GCM ile şifrelenir.

**Sonuç:** ✅ BAŞARILI

### 6.4 Wireshark Capture (Mode 3 - OBFS)

**Wireshark Ayarları:**
1. Interface: Loopback (Npcap Loopback Adapter)
2. Filter: `tcp.port == 5000`

**Gözlemlenen:**
- TCP bağlantısı kurulur (SYN, SYN-ACK, ACK)
- HTTP POST `/data` endpoint'ine istek
- Body'de binary transport paketi (10-byte header + payload)
- Response'da ACK paketi

**Karşılaştırma:**
| Mod | Wireshark Filter | Payload |
|-----|------------------|----------|
| Default/Secure | `ip.proto == 253` | Binary (Raw IP) |
| OBFS | `tcp.port == 5000` | HTTP POST body |
| SecureOBFS | `tcp.port == 5000` | HTTP POST body (encrypted) |

### 6.5 Timeout/Retransmission Test

Server kapalıyken client mesaj göndermeye çalışır:
```
Timeout (seq=1), deneme 1/3
Timeout (seq=1), deneme 2/3
Timeout (seq=1), deneme 3/3
Gönderme başarısız, cevap gelmedi
```

**Sonuç:** ✅ Retransmission çalışıyor

### 6.6 Test Araçları Notu

> **Not:** Client ve server'a test kolaylığı için `argparse` ile komut satırı argümanları ekledim. Bu özellikler opsiyoneldir ve varsayılan olarak kapalıdır. Argüman vermeden `python server.py` yazılınca interaktif mod (eskisi gibi) çalışır.
>
> Test argümanları: `--verbose`, `--auto-test N`, `--simulate-loss %`, `--stats`
>
> Bu özellikler sadece Wireshark capture ve retransmission testleri için eklenmiştir.

---

## 7. Professor's Notes Compliance

| Requirement | Implementation | File |
|-------------|----------------|------|
| Raw Socket proto 253 | ✅ `PROTO = 253` | carrier.py:10 |
| IP Header stripping | ✅ IHL extraction | carrier.py:56-60 |
| Message Type (Req/Res) | ✅ FLAGS: DATA/ACK | protocol.py:10-12 |
| struct Big-Endian | ✅ `"!BBBBHHH"` | protocol.py:58 |
| Sequence Number | ✅ 0-255 wrapping | transport.py:49 |
| Timeout & Retransmit | ✅ 2s, 3 retries | transport.py:40-41 |
| Length field | ✅ 2 bytes | protocol.py header |
| Reserved field | ✅ 2 bytes | protocol.py header |
| Checksum | ✅ 16-bit sum | protocol.py:20-28 |

---

## 8. Appendix

### 8.1 File List

| File | Description |
|------|-------------|
| protocol.py | Transport katmanı header ve checksum |
| transport.py | Stop-and-Wait ARQ, tp_send/tp_recv API |
| carrier.py | Raw Socket ve HTTP taşıyıcılar |
| security.py | AES-GCM, XOR, Base64 şifreleme |
| app_protocol.py | Uygulama mesaj tipleri ve state machine |
| client.py | İstemci programı |
| server.py | Sunucu programı (Flask OBFS dahil) |
| WIRESHARK_TESTING.md | Wireshark test rehberi |

### 8.2 Dependencies

```
requests==2.31.0
flask==3.0.0
cryptography==41.0.7
pytest==7.4.3
```

### 8.3 Commands Reference

```powershell
# Setup
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run tests
python -m pytest tests/ -v

# Run server (Mode 3)
python server.py  # Select 3

# Run client (Mode 3)
python client.py  # Select 3
```

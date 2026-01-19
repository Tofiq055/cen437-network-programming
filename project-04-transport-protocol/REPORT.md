# CEN437 – Network Programming
# Project 04: Custom Transport & Secure Application Protocol over HTTPS

---

**Submitted by:**  
**Student Name:** Tofig VALIYEV  
**Student ID:** 2020555303  
**Section:** A  
**Submission Date:** 05 January 2026  

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [System Overview & Architecture](#2-system-overview--architecture)
3. [Transport Protocol Specification](#3-transport-protocol-specification)
4. [Application Protocol Specification](#4-application-protocol-specification)
5. [Security Design](#5-security-design)
6. [HTTPS Carrier & Obfuscation Design](#6-https-carrier--obfuscation-design)
7. [Test Scenarios & Results](#7-test-scenarios--results)
8. [Execution Guide](#8-execution-guide)
9. [Conclusion](#9-conclusion)
10. [Appendix](#10-appendix)

---

## 1. Introduction

Bu projede, ders kapsamında öğrendiğimiz network programlama konseptlerini uygulayarak kendi özel transport ve application layer protokollerimi tasarladım ve implement ettim. Projenin amacı, TCP/UDP gibi standart protokollerin nasıl çalıştığını daha iyi anlamak ve bunların üstüne güvenli bir mesajlaşma sistemi kurmaktı.

Projede 4 farklı mod desteklenmektedir:

| Mod | Taşıyıcı | Şifreleme | Kullanım Senaryosu |
|-----|----------|-----------|-------------------|
| Default | Raw Socket | Yok | Hızlı, basit mesajlaşma |
| Secure | Raw Socket | AES-GCM | Güvenli mesajlaşma |
| OBFS | HTTPS | Yok | Firewall bypass |
| Secure OBFS | HTTPS | AES-GCM | Maksimum güvenlik |

Projeyi Python 3 ile geliştirdim çünkü socket programlama ve hızlı prototipleme için uygun. `cryptography` kütüphanesi ile AES şifreleme, `Flask` ile HTTPS server implementasyonu yaptım.

---

## 2. System Overview & Architecture

### 2.1 Layered Architecture

Projede katmanlı mimari kullanarak her katmanın sadece kendi işiyle ilgilenmesini sağladım. Bu sayede kod daha modüler ve test edilebilir oldu.

```
┌─────────────────────────────────────────────────┐
│           APPLICATION LAYER                      │
│    client.py / server.py                        │
│    Mesaj tipleri: HELLO, MSG, BYE, ERROR        │
│    application/protocol.py, security.py         │
└─────────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────┐
│           TRANSPORT LAYER                        │
│    transport/protocol.py, reliable.py           │
│    API: tp_send(), tp_recv(), tp_init()         │
│    Stop-and-Wait ARQ, Checksum, Seq/Ack         │
└─────────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────┐
│           CARRIER LAYER                          │
│    https_carrier.py                             │
│    RawSocketCarrier  │  HttpCarrierClient       │
│    (Proto 253)       │  (HTTPS POST)            │
└─────────────────────────────────────────────────┘
```

### 2.2 Project Structure

Dosya organizasyonunu şu şekilde yaptım:

```
project04/
├── transport/                  # Transport layer modülü
│   ├── __init__.py            # Public API export
│   ├── protocol.py            # Header yapısı, checksum, paket işlemleri
│   └── reliable.py            # Stop-and-Wait ARQ, tp_send/tp_recv
│
├── application/               # Application layer modülü
│   ├── __init__.py            # Public API export
│   ├── protocol.py            # Mesaj tipleri, state machine
│   └── security.py            # AES-GCM şifreleme
│
├── https_carrier.py           # Carrier implementations (Raw + HTTP)
├── client.py                  # Client programı
├── server.py                  # Server programı (Flask dahil)
├── cert.pem                   # Self-signed SSL certificate
├── key.pem                    # SSL private key
└── REPORT.md                  # Bu dosya
```

### 2.3 Data Flow

Bir mesajın client'tan server'a ulaşma süreci:

```
1. Client:  "Merhaba" yazıyor
           ↓
2. Application Layer:  create_data_message("Merhaba")
           ↓                → JSON: {"type": 5, "payload": "Merhaba"}
3. Security (Secure mod):  AES-GCM ile şifrele
           ↓                → nonce + ciphertext
4. Transport Layer:  build_packet(seq=1, data)
           ↓                → 10-byte header + encrypted payload
5. Carrier:  send (Raw Socket veya HTTPS POST)
           ↓
6. Network:  ─────────────────────────────────►
           ↓
7. Server Carrier:  recv()
           ↓
8. Transport Layer:  parse_packet(), checksum doğrula
           ↓                → ACK gönder
9. Security:  decrypt()
           ↓
10. Application:  parse_app_message()
           ↓                → "Merhaba" göster
```

---

## 3. Transport Protocol Specification

### 3.1 Header Format (10 Bytes)

Kendi transport protokolümü tasarlarken, TCP header'ından ilham aldım ama basitleştirdim. 10 byte'lık header aşağıdaki alanları içeriyor:

```
 Byte:    0        1        2        3        4-5      6-7      8-9
       +--------+--------+--------+--------+--------+--------+--------+
       |Version | Flags  |  Seq   |  Ack   | Length | Chksum |Reserved|
       +--------+--------+--------+--------+--------+--------+--------+
          1B       1B       1B       1B       2B       2B       2B
```

**RFC-style diagram:**

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|    Version    |     Flags     |   Sequence    |   Ack Number  |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|         Payload Length        |            Checksum           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|           Reserved            |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

### 3.2 Field Descriptions

| Alan | Boyut | Açıklama |
|------|-------|----------|
| **Version** | 1 byte | Protokol versiyonu. Şu an `0x01`. İlerde backward compatibility için |
| **Flags** | 1 byte | Paket tipi: `0x01`=DATA, `0x02`=ACK, `0x04`=CONTROL |
| **Sequence** | 1 byte | Gönderilen paketin sıra numarası (0-255, circular) |
| **Ack Number** | 1 byte | ACK paketlerinde, hangi seq'in onaylandığı |
| **Length** | 2 bytes | Payload uzunluğu (Big-Endian) |
| **Checksum** | 2 bytes | Payload üzerinden hesaplanan 16-bit checksum |
| **Reserved** | 2 bytes | İleride kullanım için ayrılmış (şu an 0) |

### 3.3 Struct Pack Format

Python'da `struct` modülü ile Big-Endian formatında header oluşturuyorum:

```python
import struct

# Header oluşturma
header = struct.pack("!BBBBHHH",
    version,    # B = unsigned char (1 byte)
    flags,      # B
    seq,        # B  
    ack_num,    # B
    length,     # H = unsigned short (2 bytes)
    checksum,   # H
    reserved    # H
)
# ! = network byte order (big-endian)
```

Bu format sayesinde farklı platformlarda byte order sorunu yaşanmıyor.

### 3.4 Flag Values

FLAGS byte'ını bit olarak kullanıyorum:

```python
FLAG_DATA    = 0x01  # Bit 0: Normal veri paketi
FLAG_ACK     = 0x02  # Bit 1: Acknowledgment
FLAG_CONTROL = 0x04  # Bit 2: Kontrol mesajı (heartbeat vb.)
```

Server tarafında, sadece `FLAG_DATA` set olan paketleri işliyorum. Bu sayede kendi gönderdiği ACK'ları tekrar işleme almıyor (sonsuz döngü önlemi).

### 3.5 Reliability: Stop-and-Wait ARQ

Derste öğrendiğimiz Stop-and-Wait ARQ algoritmasını implement ettim:

**Algoritma:**

```
Gönderici:
1. Seq numarası ata (0-255 arası, circular)
2. Paketi gönder
3. Timer başlat (2 saniye)
4. ACK bekle
   - Doğru ACK gelirse → Başarılı, bir sonraki seq
   - Timeout olursa → Tekrar gönder (max 3 deneme)
   - Yanlış ACK gelirse → Bekle

Alıcı:
1. Paket al
2. Checksum kontrol et (yanlışsa at)
3. FLAG_DATA mı kontrol et
4. Duplicate mı kontrol et (aynı seq daha önce gelmiş mi)
5. ACK gönder (ack_num = gelen seq)
6. Duplicate değilse payload'u üst katmana ilet
```

**Kod implementasyonu (transport/reliable.py):**

```python
def send_reliable(self, data: bytes, dest) -> bool:
    self.seq_num = (self.seq_num + 1) % 256  # Circular 0-255
    current_seq = self.seq_num
    
    packet = build_packet(msg_type=1, seq=current_seq, payload=data, 
                          ack_num=0, flags=FLAG_DATA)
    
    for attempt in range(self.max_retries):  # 3 deneme
        self.carrier.send(packet, dest)
        
        start = time.time()
        while time.time() - start < self.timeout:  # 2 saniye
            recv_data, src_addr = self.carrier.recv()
            
            if recv_data:
                ver, flags, seq, ack, length, cksum, reserved, payload = parse_packet(recv_data)
                if (flags & FLAG_ACK) and ack == current_seq:
                    return True  # ACK alındı, başarılı
        
        print(f"Timeout (seq={current_seq}), deneme {attempt+1}/{self.max_retries}")
        self.retransmission_count += 1
    
    return False  # Tüm denemeler başarısız
```

### 3.6 Error Detection: Checksum

Basit bir 16-bit checksum implementasyonu yaptım. Her byte'ı topluyorum ve 0xFFFF ile maskeliyorum:

```python
def calculate_checksum(data: bytes) -> int:
    """
    Basit 16-bit checksum.
    Payload'daki tüm byte'ları topla, 16-bit mask uygula.
    """
    total = 0
    for b in data:
        total += b
    return total & 0xFFFF
```

Alıcı tarafında bu checksum header'daki değerle karşılaştırılıyor. Eşleşmezse paket atılıyor:

```python
calc_checksum = calculate_checksum(payload)
if calc_checksum != recv_checksum:
    raise ValueError("Checksum hatasi")
```

### 3.7 API Functions

Transport layer, application layer'a temiz bir API sunuyor:

| Fonksiyon | Açıklama |
|-----------|----------|
| `tp_init(mode, is_server, server_url)` | Transport başlat, session_id döner |
| `tp_send(session_id, data, dest)` | Veri gönder, ACK bekle |
| `tp_recv(session_id)` | Veri al (blocking) |
| `tp_close(session_id)` | Session kapat |

Application layer (client.py/server.py) bu fonksiyonları kullanıyor, raw socket'lere doğrudan erişmiyor.

---

## 4. Application Protocol Specification

### 4.1 Message Types

Application katmanında 8 farklı mesaj tipi tanımladım:

| Tip Adı | Değer | Kullanım |
|---------|-------|----------|
| MSG_HELLO | 1 | Bağlantı başlatma isteği |
| MSG_HELLO_ACK | 2 | Bağlantı kabul |
| MSG_MODE_SELECT | 3 | Çalışma modu seçimi |
| MSG_MODE_ACK | 4 | Mod kabul |
| MSG_DATA | 5 | Normal mesaj verisi |
| MSG_DATA_ACK | 6 | Mesaj alındı onayı |
| MSG_ERROR | 7 | Hata bildirimi |
| MSG_BYE | 8 | Bağlantı sonlandırma |

### 4.2 Message Format

Mesajları JSON formatında serialize ediyorum. Bu format hem okunabilir hem de genişletilebilir:

```json
{
    "type": 5,
    "payload": "Merhaba, bu bir test mesajıdır",
    "extra": {}
}
```

**Python implementasyonu (application/protocol.py):**

```python
class AppMessage:
    def __init__(self, msg_type: int, payload: str = "", extra: dict = None):
        self.msg_type = msg_type
        self.payload = payload
        self.extra = extra or {}
    
    def to_bytes(self) -> bytes:
        data = {"type": self.msg_type, "payload": self.payload, "extra": self.extra}
        return json.dumps(data).encode('utf-8')
    
    @staticmethod
    def from_bytes(data: bytes) -> 'AppMessage':
        obj = json.loads(data.decode('utf-8'))
        return AppMessage(obj.get("type"), obj.get("payload", ""), obj.get("extra", {}))
```

### 4.3 State Machine

Bağlantı durumunu takip etmek için basit bir state machine tasarladım:

```
    ┌──────────┐
    │   INIT   │  Başlangıç durumu
    └────┬─────┘
         │ Client: HELLO gönder
         ▼
   ┌───────────────┐
   │  HELLO_SENT   │  HELLO gönderildi, cevap bekleniyor
   └───────┬───────┘
           │ Server: HELLO_ACK al
           ▼
   ┌───────────────┐
   │   CONNECTED   │  Bağlantı kuruldu
   └───────┬───────┘
           │ Client: MODE_SELECT gönder
           ▼
   ┌───────────────┐
   │   MODE_SENT   │  Mod seçimi gönderildi
   └───────┬───────┘
           │ Server: MODE_ACK al
           ▼
   ┌───────────────┐
   │     READY     │  Mesajlaşmaya hazır
   └───────┬───────┘
           │ BYE mesajı
           ▼
   ┌───────────────┐
   │  TERMINATED   │  Bağlantı sonlandı
   └───────────────┘
```

**Not:** Demo kolaylığı için, client.py'de handshake bypass ediliyor ve direkt READY state'ine geçiliyor. Gerçek bir uygulamada tam handshake yapılmalı.

---

## 5. Security Design

### 5.1 Encryption Algorithm

AES-GCM (Galois/Counter Mode) kullanıyorum çünkü:
- **Authenticated encryption:** Hem gizlilik hem bütünlük sağlıyor
- **Yaygın kullanım:** TLS 1.3'te de kullanılıyor
- **Python desteği:** `cryptography` kütüphanesinde optimize edilmiş

**Parametreler:**
- Key size: 256 bit (32 bytes)
- Nonce: 12 bytes (her paket için rastgele)
- Authentication tag: 16 bytes (GCM tarafından otomatik ekleniyor)

### 5.2 Key Management

Bu projede basitlik için **pre-shared key** kullanıyorum:

```python
# application/security.py
self.key = b"0123456789abcdef0123456789abcdef"  # 32 bytes = 256 bit
```

**Gerçek dünya uygulamasında:**
- Diffie-Hellman veya ECDH ile key exchange yapılmalı
- Key rotation mekanizması olmalı
- Key'ler güvenli bir şekilde saklanmalı

### 5.3 Encryption Flow

```python
# application/security.py - SimpleAES class

def encrypt(self, plaintext: bytes) -> bytes:
    nonce = os.urandom(12)  # Her paket için unique nonce
    ciphertext = self.aesgcm.encrypt(nonce, plaintext, None)
    return nonce + ciphertext  # Nonce başa ekleniyor

def decrypt(self, data: bytes) -> bytes:
    if len(data) < 12:
        raise ValueError("Veri cok kisa")
    nonce = data[:12]
    ciphertext = data[12:]
    return self.aesgcm.decrypt(nonce, ciphertext, None)
```

### 5.4 Extra Credit: Additional Encoding

Ders notlarında belirtilen ekstra encoding'leri de implement ettim:

**XOR Encoding:**
```python
def xor_encode(data: bytes, key: int = 0x42) -> bytes:
    return bytes([b ^ key for b in data])
```

**Base64 Encoding:**
```python
def base64_encode(data: bytes) -> bytes:
    return base64.b64encode(data)
```

**SecurityPipeline** sınıfı tüm bu encoding'leri zincirleme uyguluyor:
```
plaintext → AES encrypt → XOR → Base64 → transport
```

---

## 6. HTTPS Carrier & Obfuscation Design

### 6.1 Obfuscation Konsepti

OBFS modlarında, transport paketlerimizi normal HTTPS trafiği gibi gösteriyoruz. Bu sayede:
- Deep Packet Inspection (DPI) bypass edilebiliyor
- Protokol-spesifik firewall kuralları atlatılabiliyor
- Trafik normal web trafiği gibi görünüyor

### 6.2 Carrier Implementations

İki farklı carrier implementasyonu var:

**1. RawSocketCarrier (Default/Secure modları):**
```python
class RawSocketCarrier(Carrier):
    def __init__(self, is_server=False):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, PROTO)
        # PROTO = 253 (experimental protocol number)
    
    def send(self, data: bytes, dest):
        self.sock.sendto(data, (dest[0], 0))
    
    def recv(self):
        packet, addr = self.sock.recvfrom(65535)
        # IP header strip
        ihl = (packet[0] & 0x0F) * 4
        payload = packet[ihl:]
        return payload, addr
```

**2. HttpCarrierClient (OBFS modları):**
```python
class HttpCarrierClient(Carrier):
    def __init__(self, server_url):
        self.session = requests.Session()
        self.session.verify = False  # Self-signed cert için
    
    def send(self, data: bytes, dest=None):
        response = self.session.post(self.server_url + "/data", data=data)
        if response.status_code == 200:
            self.response_buffer.append(response.content)
    
    def recv(self):
        if self.response_buffer:
            return self.response_buffer.pop(0), (SERVER_IP, SERVER_PORT)
        return None, None
```

### 6.3 HTTPS Server (Flask)

Server tarafında Flask kullanarak HTTPS endpoint'leri oluşturdum:

```python
# server.py - OBFS mode
app = Flask(__name__)

@app.route('/data', methods=['POST'])
def handle_data():
    raw_packet = request.data  # Binary transport paketi
    
    # Transport header parse
    ver, flags, seq, ack, length, cksum, reserved, payload = parse_packet(raw_packet)
    
    # Decrypt if secure mode
    if security_ctx:
        payload = security_ctx.decrypt(payload)
    
    # Application message parse
    app_msg = parse_app_message(payload)
    print(f"[RECEIVED]: {app_msg.payload}")
    
    # ACK döndür
    ack_packet = build_packet(msg_type=2, seq=0, payload=b"", ack_num=seq, flags=FLAG_ACK)
    return ack_packet, 200

# HTTPS ile çalıştır
app.run(host='0.0.0.0', port=5000, ssl_context=('cert.pem', 'key.pem'))
```

### 6.4 Packet Encapsulation

OBFS modunda HTTP trafiği şöyle görünüyor:

**Request:**
```http
POST /data HTTP/1.1
Host: 127.0.0.1:5000
Content-Type: application/octet-stream
Content-Length: 45

[10-byte transport header][encrypted payload]
```

**Response:**
```http
HTTP/1.1 200 OK
Content-Type: application/octet-stream

[10-byte ACK header]
```

### 6.5 SSL Certificate

Self-signed certificate oluşturmak için:
```bash
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes
```

Proje klasöründe hazır `cert.pem` ve `key.pem` dosyaları mevcut.

---

## 7. Test Scenarios & Results

### 7.1 Test Environment

- **OS:** Windows 11
- **Python:** 3.11
- **Network:** Loopback (127.0.0.1)

### 7.2 Mode 1: Default (Raw Socket, No Encryption)

**Test Adımları:**
1. Terminal 1 (Admin):
   ```powershell
   python server.py --mode 1
   ```
2. Terminal 2 (Admin):
   ```powershell
   python client.py --mode 1
   ```
3. Client'ta "Test mesaji 1" yazıp Enter

**Sonuç:**
```
# Server output:
[DEFAULT] [RECEIVED]: Test mesaji 1

# Client output:
[DEFAULT] [Sent]
```

**Status:** ✅ BAŞARILI

### 7.3 Mode 2: Secure (Raw Socket + AES)

Aynı adımlar, `--mode 2` ile.

**Sonuç:** Mesaj AES-GCM ile şifrelenerek gönderiliyor. ✅ BAŞARILI

### 7.4 Mode 3: OBFS (HTTPS, No Encryption)

**Test Adımları:**
1. Server:
   ```powershell
   python server.py --mode 3
   ```
2. Client:
   ```powershell
   python client.py --mode 3
   ```

**Sonuç:** Trafik HTTPS üzerinden gidiyor, Wireshark'ta TLS handshake görülüyor. ✅ BAŞARILI

### 7.5 Mode 4: Secure OBFS (HTTPS + AES)

En güvenli mod. Hem HTTPS tunneling hem AES encryption.

**Sonuç:** ✅ BAŞARILI

### 7.6 Packet Loss Test (Retransmission)

Server kapalıyken client test:

```powershell
python client.py --mode 1 --auto-test 3 --stats
```

**Output:**
```
Timeout (seq=1), deneme 1/3
Timeout (seq=1), deneme 2/3
Timeout (seq=1), deneme 3/3
[Error: Send failed]

======== SESSION STATISTICS ========
  Packets Sent:      3
  Packets Received:  0
  Retransmissions:   9
  Timeouts:          3
====================================
```

Retransmission mekanizması çalışıyor. ✅

### 7.7 Packet Loss Simulation

`--simulate-loss` parametresi ile paket kaybı simülasyonu:

```powershell
# Server - %30 paket kaybı simülasyonu
python server.py --mode 1 --simulate-loss 30 --stats
```

**Sonuç:** Bazı paketler drop ediliyor, client retransmit ediyor, iletişim devam ediyor. ✅

### 7.8 Wireshark Capture

#### Wireshark Filtreleri

| Mod | Transport | Wireshark Filter |
|-----|-----------|------------------|
| Default (1) | Raw IP | `ip.proto == 253` |
| Secure (2) | Raw IP | `ip.proto == 253` |
| OBFS (3) | HTTPS | `tcp.port == 5000` veya `tcp.port == 5000 and tls` |
| SecureOBFS (4) | HTTPS | `tcp.port == 5000` veya `tcp.port == 5000 and tls` |

> **Not:** Windows loopback adapter'da TLS paketi "TLS" olarak görünmeyebilir, sadece "TCP" olarak görünür. Bu normaldir - trafik yine de şifrelidir.

**Arayüz:** Loopback / Npcap Loopback Adapter

#### Beklenen Sonuçlar

**Mode 1 (Default):**
- `ip.proto == 253` ile custom protokol trafiği görünür
- Plaintext payload hexdump'ta okunabilir

**Mode 2 (Secure):**
- `ip.proto == 253` ile custom protokol trafiği görünür
- Encrypted payload (`\x9f\x2a\x7b...` random bytes)

**Mode 3 (OBFS - HTTPS):**
- TLS handshake (Client Hello, Server Hello)
- Encrypted Application Data
- İçerik okunamaz (TLS şifreli)

**Mode 3 (OBFS - HTTP, --no-ssl ile):**
- POST `/data` görünür
- Plaintext payload (JSON)

**Mode 4 (Secure OBFS):**
- TLS + AES çift şifreleme

#### Mod Karşılaştırması

| Mod | Transport | TLS | App Encryption | ISP Görür |
|-----|-----------|-----|----------------|-----------|
| Default | Raw IP | ❌ | ❌ | Plaintext |
| Secure | Raw IP | ❌ | ✅ AES | Encrypted |
| OBFS | HTTPS | ✅ | ❌ | TLS traffic |
| SecureOBFS | HTTPS | ✅ | ✅ AES | TLS traffic |

#### Capture Dosyaları

Demo için oluşturulabilecek dosyalar:

| Dosya | Açıklama |
|-------|----------|
| `default_mode_basic.pcapng` | Raw IP, plaintext |
| `secure_mode_encrypted.pcapng` | Raw IP, AES |
| `obfs_mode_https.pcapng` | HTTPS/TLS |
| `secure_obfs_mode.pcapng` | HTTPS + AES |

### 7.9 Unit Tests

```powershell
# Tüm testleri çalıştır
python -m pytest tests/ -v

# Sadece protocol testleri
python -m pytest tests/test_protocol.py -v

# Sadece security testleri
python -m pytest tests/test_security.py -v
```

**Beklenen Çıktı:** `16 passed`

| Test File | Tests | Status |
|-----------|-------|--------|
| test_protocol.py | 6 | ✅ PASSED |
| test_security.py | 10 | ✅ PASSED |

---

## 8. Execution Guide

### 8.1 Prerequisites

```powershell
# Python 3.8+ gerekli
python --version

# Virtual environment oluştur (opsiyonel ama önerilir)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Bağımlılıkları yükle
pip install flask cryptography requests pyopenssl
```

### 8.2 Running Mode 1: Default

```powershell
# Terminal 1 (Admin olarak çalıştır - Raw socket için gerekli)
python server.py --mode 1

# Terminal 2 (Admin olarak çalıştır)
python client.py --mode 1
```

### 8.3 Running Mode 2: Secure

```powershell
# Terminal 1 (Admin)
python server.py --mode 2

# Terminal 2 (Admin)
python client.py --mode 2
```

### 8.4 Running Mode 3: OBFS

```powershell
# Terminal 1 (Admin gerekmez)
python server.py --mode 3

# Terminal 2
python client.py --mode 3
```

### 8.5 Running Mode 4: Secure OBFS

```powershell
# Terminal 1
python server.py --mode 4

# Terminal 2
python client.py --mode 4
```

### 8.6 Interactive Mode

Argüman verilmezse interaktif mod menüsü açılır:

```powershell
python server.py
# Çıktı:
# Mode Selection:
# 1. Default (Raw Socket, No Encryption)
# 2. Secure (Raw Socket, AES Encrypted)
# 3. OBFS (HTTPS, No Encryption)
# 4. Secure OBFS (HTTPS, AES Encrypted)
# Select mode (1-4): _
```

### 8.7 Test & Debug Arguments

| Argüman | Açıklama | Örnek |
|---------|----------|-------|
| `--verbose` | Detaylı log | `--verbose` |
| `--auto-test N` | N adet test mesajı gönder | `--auto-test 5` |
| `--simulate-loss %` | Paket kaybı simülasyonu | `--simulate-loss 20` |
| `--stats` | Sonunda istatistik göster | `--stats` |
| `--port N` | Farklı port (OBFS için) | `--port 8443` |
| `--no-ssl` | HTTP kullan (test) | `--no-ssl` |

**Örnek test komutu:**
```powershell
python client.py --mode 3 --auto-test 10 --stats --verbose
```

### 8.8 Sık Karşılaşılan Hatalar ve Çözümleri

| Hata | Çözüm |
|------|-------|
| `PermissionError: Raw Socket` | Terminali **Yönetici** olarak çalıştır |
| `No module named pytest` | `pip install pytest` |
| `ModuleNotFoundError: cryptography` | `pip install -r requirements.txt` |
| `Connection refused (OBFS)` | Önce server'ı başlat |
| `OSError: Address already in use` | Port 5000 kullanan processi kapat |
| `SSL: CERTIFICATE_VERIFY_FAILED` | Normal - self-signed certificate, client `verify=False` ile çalışır |

### 8.9 Hızlı Komut Referansı

```powershell
# Bağımlılıkları yükle
pip install -r requirements.txt

# Unit testleri çalıştır
python -m pytest tests/ -v

# HTTPS ile OBFS test (varsayılan)
python server.py -m 3 -v
python client.py -m 3 -v --auto-test 5 --stats

# HTTP ile test (development)
python server.py -m 3 --no-ssl -v
python client.py -m 3 --no-ssl -v

# Retransmission testi
python server.py -m 1 --simulate-loss 50 -v
python client.py -m 1 --auto-test 5 --stats
```

---

## 9. Conclusion

Bu projede aşağıdaki konuları öğrendim ve uyguladım:

1. **Transport Protocol Design:** Kendi header formatımı tasarlamak ve struct ile implement etmek
2. **Reliable Data Transfer:** Stop-and-Wait ARQ algoritması, timeout ve retransmission
3. **Error Detection:** Checksum hesaplama ve doğrulama
4. **Encryption:** AES-GCM ile authenticated encryption
5. **HTTPS Tunneling:** Transport paketlerini HTTP üzerinden taşıma
6. **Modular Architecture:** Katmanlı mimari ile separation of concerns

Projenin en zor kısmı raw socket programlama oldu çünkü Windows'ta admin yetkisi gerektiriyor ve IP header'ı manuel olarak parse etmek gerekiyor. HTTPS carrier implementasyonu daha kolay oldu çünkü Flask bunu çoğunlukla soyutluyor.

İleriye dönük geliştirmeler:
- Diffie-Hellman key exchange
- Multi-client support
- Go-Back-N veya Selective Repeat ARQ
- UDP üzerinden çalışma (şu an raw IP)

---

## 10. Appendix

### 10.1 File Descriptions

| Dosya | Satır | Açıklama |
|-------|-------|----------|
| transport/protocol.py | 106 | Header, checksum, paket build/parse |
| transport/reliable.py | 198 | Stop-and-Wait ARQ, tp_* API |
| transport/__init__.py | 35 | Public export |
| application/protocol.py | 151 | Mesaj tipleri, state machine |
| application/security.py | 89 | AES-GCM, XOR, Base64 |
| application/__init__.py | 43 | Public export |
| https_carrier.py | 122 | Raw socket + HTTP carrier |
| client.py | 313 | Client programı |
| server.py | 371 | Server programı |

### 10.2 Dependencies

```
flask>=3.0.0
cryptography>=41.0.0
requests>=2.31.0
pyopenssl>=23.0.0
```

### 10.3 References

- RFC 793: TCP Specification (header format inspiration)
- Kurose & Ross, Computer Networking (Stop-and-Wait ARQ)
- Python struct module documentation
- Flask SSL documentation
- cryptography library (AES-GCM)

---

**Total Pages:** ~10  
**Word Count:** ~2500

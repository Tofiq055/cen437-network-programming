# CEN437 Project 04 - Proje Raporu

**Öğrenci:** Tofig VALIYEV  
**Öğrenci No:** 2020555303  
**Tarih:** 05 Ocak 2026

---

## 1. Proje Hakkında

Bu projede, CEN437 dersi kapsamında öğrendiğimiz network programlama konseptlerini kullanarak kendi transport ve application layer protokollerimi tasarladım. Proje 4 farklı modda çalışabilen bir mesajlaşma sistemi içeriyor:

| Mod | Açıklama |
|-----|----------|
| Default | Raw socket ile basit mesajlaşma |
| Secure | Raw socket + AES şifreleme |
| OBFS | HTTPS üzerinden mesajlaşma |
| Secure OBFS | HTTPS + AES şifreleme |

---

## 2. Kullanılan Kaynaklar

Projeyi geliştirirken aşağıdaki kaynaklardan faydalandım:

### Ders Materyalleri
- **Week 11 ders notları** - Raw socket kullanımı ve MyL4Protocol.py örneği
- **Week 7-8 ders notları** - Stop-and-Wait ARQ algoritması

### Online Kaynaklar
- Geliştirme süresindeki çıkan sorunları çözmek için Gemini kullandım, kodları kendim yazmak şartıyla. 
- Python `struct` modülü dokümantasyonu (https://docs.python.org/3/library/struct.html)
- Flask SSL/TLS dokümantasyonu (https://flask.palletsprojects.com/)
- `cryptography` kütüphanesi AES-GCM örnekleri (https://cryptography.io/)
- Stack Overflow - Raw socket Windows permissions sorunları

### RFC Dokümanları
- RFC 793 (TCP) - Header format tasarımı için referans
- RFC 5116 - AES-GCM authenticated encryption

---

## 3. Kullanılan Kütüphaneler

### Python Standard Library
| Kütüphane | Kullanım Amacı |
|-----------|----------------|
| `socket` | Raw socket oluşturma ve network I/O |
| `struct` | Binary header packing/unpacking (Big-Endian) |
| `json` | Application mesajlarını serialize etme |
| `time` | Timeout mekanizması |
| `os` | Random nonce üretimi (os.urandom) |
| `argparse` | Komut satırı argümanları |
| `uuid` | Session ID üretimi |
| `base64` | Base64 encoding (ekstra kredi için) |

### Harici Kütüphaneler (pip install)
| Kütüphane | Versiyon | Kullanım Amacı |
|-----------|----------|----------------|
| `flask` | 3.0.0 | HTTPS server (OBFS modları için) |
| `cryptography` | 41.0.7 | AES-GCM şifreleme |
| `requests` | 2.31.0 | HTTP client (OBFS modları için) |
| `pyopenssl` | 23.0.0 | Flask SSL desteği |
| `pytest` | 7.4.3 | Unit testler |

### Kurulum Komutu
```powershell
pip install -r requirements.txt
```

---

## 4. Dosya Yapısı

### Modüler Paketler
| Klasör | Açıklama |
|--------|----------|
| `transport/` | Transport katmanı modülü |
| `application/` | Uygulama katmanı modülü |

### Kod Dosyaları
| Dosya | Açıklama |
|-------|----------|
| `transport/protocol.py` | Transport protokolü (header yapısı, checksum) |
| `transport/reliable.py` | Güvenilir veri transferi (Stop-and-Wait ARQ, tp_send/tp_recv) |
| `application/protocol.py` | Uygulama protokolü (mesaj tipleri, state machine) |
| `application/security.py` | Şifreleme (AES-GCM, XOR, Base64) |
| `https_carrier.py` | Taşıyıcı katman (Raw Socket ve HTTP) |
| `client.py` | İstemci programı |
| `server.py` | Sunucu programı |
| `cert.pem` | SSL sertifikası (self-signed) |
| `key.pem` | SSL private key |
| `requirements.txt` | Python bağımlılıkları |


---

## 5. Ortam Kurulumu

### Adım 1: Proje klasörüne git
```powershell
cd "project04's files"
```

### Adım 2: Virtual Environment oluştur (ilk seferde)
```powershell
python -m venv venv
```

### Adım 3: Virtual Environment'ı aktif et
```powershell
.\venv\Scripts\Activate.ps1
```

### Adım 4: Bağımlılıkları yükle
```powershell
pip install -r requirements.txt
```

---

## 6. Projeyi Çalıştırma

Her mod için **2 ayrı terminal** açman gerekiyor (biri server, biri client).

### 6.1 Mode 1: Default (Raw Socket, Şifresiz)

**Admin olarak PowerShell açın:**

```powershell
# Terminal 1 - Server (Admin gerekli!)
python server.py --mode 1 --verbose

# Terminal 2 - Client (Admin gerekli!)
python client.py --mode 1 --verbose
```

Client'ta mesaj yazıp Enter'a basın. Server'da mesaj görünecek.

### 6.2 Mode 2: Secure (Raw Socket + AES)

```powershell
# Terminal 1 - Server (Admin gerekli!)
python server.py --mode 2 --verbose

# Terminal 2 - Client (Admin gerekli!)
python client.py --mode 2 --verbose
```

**Çift Koruma:** Mesaj AES-GCM ile şifrelenerek gönderiliyor.

### 6.3 Mode 3: OBFS (HTTPS, Şifresiz)

**Admin yetkisi gerekmez:**

```powershell
# Terminal 1 - Server
python server.py --mode 3 --verbose

# Terminal 2 - Client
python client.py --mode 3 --verbose
```

**HTTP ile Test (development için):**
```powershell
python server.py --mode 3 --no-ssl --verbose
python client.py --mode 3 --no-ssl --verbose
```

### 6.4 Mode 4: Secure OBFS (HTTPS + AES)

```powershell
# Terminal 1 - Server
python server.py --mode 4 --verbose

# Terminal 2 - Client
python client.py --mode 4 --verbose
```

**Çift Koruma:** TLS (transport) + AES-GCM (application)

### 6.5 İnteraktif Mod (Argümansız)

Argüman vermezseniz menü açılır:

```powershell
python server.py
```

Çıktı:
```
Mode Selection:
1. Default (Raw Socket, No Encryption)
2. Secure (Raw Socket, AES Encrypted)
3. OBFS (HTTPS, No Encryption)
4. Secure OBFS (HTTPS, AES Encrypted)

Select mode (1-4): _
```

---

## 7. Komut Satırı Argümanları

### Client Argümanları
| Argüman | Açıklama |
|---------|----------|
| `--mode, -m` | Mod seçimi (1/2/3/4) |
| `--verbose, -v` | Detaylı log |
| `--no-ssl` | HTTP kullan (test için, varsayılan HTTPS) |
| `--auto-test N` | N adet otomatik test mesajı |
| `--simulate-loss %` | Paket kaybı simülasyonu |
| `--stats` | İstatistikleri göster |

### Server Argümanları
| Argüman | Açıklama |
|---------|----------|
| `--mode, -m` | Mod seçimi |
| `--port, -p` | Port numarası (varsayılan: 5000) |
| `--verbose, -v` | Detaylı log |
| `--no-ssl` | HTTP kullan (test için, varsayılan HTTPS) |
| `--simulate-loss %` | Paket kaybı simülasyonu |
| `--stats` | İstatistikleri göster |

---
### 8 Retransmission testi
```powershell
# Server - %50 paket kaybı
python server.py --mode 1 --simulate-loss 50 --verbose

# Client
python client.py --mode 1 --auto-test 5 --stats
```

**Beklenen:**
- `Timeout (seq=X), deneme 1/3`
- `Retransmissions: N` (istatistiklerde)


## 9. Wireshark ile Test

### 9.1 Wireshark Filtreleri

| Mod | Transport | Wireshark Filter |
|-----|-----------|------------------|
| Default (1) | Raw IP | `ip.proto == 253` |
| Secure (2) | Raw IP | `ip.proto == 253` |
| OBFS (3) | HTTPS | `tcp.port == 5000` veya `tcp.port == 5000 and tls` |
| SecureOBFS (4) | HTTPS | `tcp.port == 5000` veya `tcp.port == 5000 and tls` |

> **Not:** Windows loopback adapter'da TLS paketi "TLS" olarak görünmeyebilir, sadece "TCP" olarak görünür. Bu normaldir - trafik yine de şifrelidir.

**Arayüz:** Loopback / Npcap Loopback Adapter

### 9.2 Capture Adımları

1. Wireshark aç → Loopback adapter seç
2. Filter uygula (yukarıdaki tabloya göre)
3. Server ve Client başlat
4. Mesaj gönder
5. Capture durdur ve kaydet

### 9.3 Beklenen Sonuçlar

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




## 10. Özet

- **Transport Layer:** 10-byte header, Stop-and-Wait ARQ, 16-bit checksum
- **Application Layer:** 8 mesaj tipi, JSON format, state machine
- **Security:** AES-GCM (256-bit), pre-shared key
- **OBFS:** Flask HTTPS server, self-signed certificate


Proje tüm 4 modda test edilmiş ve çalışmaktadır.

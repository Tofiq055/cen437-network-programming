# Wireshark Testing Guide

Bu rehber, proje için Wireshark ile paket yakalama ve analiz adımlarını içerir.

---

## 1. Gereksinimler

### Yazılımlar
- Wireshark (https://wireshark.org)
- Windows: Npcap (loopback desteği ile)
- Python 3.x + proje bağımlılıkları

### Ortam Kurulumu (Her Terminal İçin)
```powershell
cd "C:\Users\Tofig\conconcon\congenial-disco\project04's files"
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt   # İlk seferde
```

### Komut Satırı Argümanları

**Client:**
```
--mode, -m       : Mod seçimi (1/2/3/4)
--verbose, -v    : Detaylı log
--no-ssl         : HTTP kullan (test için, varsayılan HTTPS)
--auto-test N    : N adet otomatik test mesajı
--simulate-loss  : Paket kaybı simülasyonu (%)
--stats          : İstatistikleri göster
```

**Server:**
```
--mode, -m       : Mod seçimi
--port, -p       : Port numarası (varsayılan: 5000)
--verbose, -v    : Detaylı log
--no-ssl         : HTTP kullan (test için, varsayılan HTTPS)
--simulate-loss  : Paket kaybı simülasyonu (%)
--stats          : İstatistikleri göster
```

---

## 2. Wireshark Filtreleri

| Mod | Transport | Wireshark Filter |
|-----|-----------|------------------|
| Default (1) | Raw IP | `ip.proto == 253` |
| Secure (2) | Raw IP | `ip.proto == 253` |
| OBFS (3) | HTTPS | `tcp.port == 5000` |
| SecureOBFS (4) | HTTPS | `tcp.port == 5000` |

> **Not:** Windows loopback adapter'da TLS paketi "TLS" olarak görünmeyebilir, sadece "TCP" olarak görünür. Bu normaldir - trafik yine de şifrelidir.

**Arayüz:** Loopback / Npcap Loopback Adapter

---

## 3. Test Senaryoları

### 3.1 DEFAULT Modu (Raw IP)

```powershell
# Admin terminal gerekli!
python server.py --mode 1 --verbose
python client.py --mode 1 --verbose
```

**Filter:** `ip.proto == 253`  
**Beklenen:** Plaintext payload hexdump'ta okunabilir

---

### 3.2 SECURE Modu (Raw IP + AES)

```powershell
# Admin terminal gerekli!
python server.py --mode 2 --verbose
python client.py --mode 2 --verbose
```

**Filter:** `ip.proto == 253`  
**Beklenen:** Encrypted payload (`\x9f\x2a\x7b...` random bytes)

---

### 3.3 OBFS Modu (HTTPS)

```powershell
# HTTPS (varsayılan):
python server.py --mode 3 --verbose
python client.py --mode 3 --verbose

# HTTP (test için):
python server.py --mode 3 --no-ssl --verbose
python client.py --mode 3 --no-ssl --verbose
```

**HTTPS Filter:** `tcp.port == 5000 and tls`  
**HTTP Filter:** `tcp.port == 5000 and http`

**Beklenen (HTTPS):**
- TLS handshake (Client Hello, Server Hello)
- Encrypted Application Data
- İçerik okunamaz (TLS şifreli)

**Beklenen (HTTP):**
- POST `/data` görünür
- Plaintext payload (JSON)

---

### 3.4 SECURE OBFS Modu (HTTPS + AES)

```powershell
python server.py --mode 4 --verbose
python client.py --mode 4 --verbose
```

**Filter:** `tcp.port == 5000 and tls`

**Karşılaştırma:**

| Mod | Transport | TLS | App Encryption | ISP Görür |
|-----|-----------|-----|----------------|-----------|
| Default | Raw IP | ❌ | ❌ | Plaintext |
| Secure | Raw IP | ❌ | ✅ AES | Encrypted |
| OBFS | HTTPS | ✅ | ❌ | TLS traffic |
| SecureOBFS | HTTPS | ✅ | ✅ AES | TLS traffic |

---

## 4. Retransmission Testi

```powershell
# Server (50% paket kaybı):
python server.py --mode 1 --simulate-loss 50 --verbose

# Client:
python client.py --mode 1 --auto-test 5 --stats
```

**Beklenen:**
- `Timeout (seq=X), deneme 1/3`
- `Retransmissions: N` (istatistiklerde)

---

## 5. Teslim Dosyaları

| Dosya | Açıklama |
|-------|----------|
| `default_mode_basic.pcapng` | Raw IP, plaintext |
| `secure_mode_encrypted.pcapng` | Raw IP, AES |
| `obfs_mode_https.pcapng` | HTTPS/TLS |
| `secure_obfs_mode.pcapng` | HTTPS + AES |

---

## 6. Hızlı Komut Referansı

```powershell
# Bağımlılıkları yükle
pip install -r requirements.txt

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

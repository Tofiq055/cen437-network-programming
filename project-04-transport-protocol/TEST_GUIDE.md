# Test ve Çalıştırma Rehberi (Execution Guide)

Bu dokümantasyon projenin nasıl kurulacağını, çalıştırılacağını ve test edileceğini açıklar.

---

## 1. Gerekli Dosyalar (Deliverables)

### Kod Dosyaları
| Dosya | Açıklama |
|-------|----------|
| `protocol.py` | Transport protokolü (header yapısı, checksum) |
| `app_protocol.py` | Uygulama protokolü (mesaj tipleri, state machine) |
| `transport.py` | Güvenilir veri transferi (Stop-and-Wait ARQ, tp_send/tp_recv) |
| `carrier.py` | Taşıyıcı katman (Raw Socket ve HTTP) |
| `security.py` | Şifreleme (AES-GCM, XOR, Base64) |
| `client.py` | İstemci programı |
| `server.py` | Sunucu programı |
| `requirements.txt` | Python bağımlılıkları |
| `tests/` | Unit testler (16 test) |

### Modüler Paketler
| Klasör | Açıklama |
|--------|----------|
| `transport/` | Transport katmanı modülü |
| `application/` | Uygulama katmanı modülü |

---

## 2. Ortam Kurulumu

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

> **Not:** PowerShell'de hata alırsan şu komutu önce çalıştır:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### Adım 4: Bağımlılıkları yükle
```powershell
pip install -r requirements.txt
```

---

## 3. Otomatik Testler

```powershell
# Tüm testleri çalıştır
python -m pytest tests/ -v

# Sadece protocol testleri
python -m pytest tests/test_protocol.py -v

# Sadece security testleri
python -m pytest tests/test_security.py -v
```

**Beklenen Çıktı:** `16 passed`

---

## 4. Manuel Test Senaryoları

Her mod için **2 ayrı terminal** açman gerekiyor (biri server, biri client).

### Test 1: OBFS Modu (Mode 3) - HTTPS

**Terminal 1 - Server:**
```powershell
cd "project04's files"
.\venv\Scripts\Activate.ps1
python server.py --mode 3 --verbose
# HTTPS ile çalışır (self-signed cert)
```

**Terminal 2 - Client:**
```powershell
cd "project04's files"
.\venv\Scripts\Activate.ps1
python client.py --mode 3 --verbose
# HTTPS bağlantısı kurar
```

**HTTP ile Test (opsiyonel):**
```powershell
python server.py --mode 3 --no-ssl --verbose
python client.py --mode 3 --no-ssl --verbose
```

---

### Test 2: Secure OBFS Modu (Mode 4) - HTTPS + AES

```powershell
python server.py --mode 4 --verbose
python client.py --mode 4 --verbose
```

**Çift Koruma:** TLS (transport) + AES-GCM (application)

---

### Test 3: Raw Socket Default (Mode 1) - Admin Gerekli

1. PowerShell'i **Yönetici Olarak** aç
2. Klasöre git ve venv aktif et
3. Server: `python server.py` → Mod 1
4. Client (ayrı Admin terminal): `python client.py` → Mod 1

---

### Test 4: Raw Socket Secure (Mode 2) - Admin Gerekli + Şifreli

Aynı adımlar, mod olarak **2** seç.

---

## 5. Wireshark ile Paket Yakalama (OBFS Modları)

OBFS modlarında trafik HTTP üzerinden gittiği için Wireshark ile izlenebilir:

1. Wireshark'ı aç
2. **Loopback adapter** seç (localhost testi için)
3. Filter: `tcp.port == 5000`
4. Client'tan mesaj gönder
5. HTTP POST request'lerini gör

**Gözlemlenmesi Gereken:**
- POST `/data` endpoint'ine istek
- Body'de transport paketi (binary)
- Response'da ACK paketi

---

## 6. Test Senaryoları Özeti

| Senaryo | Mod | Beklenen Sonuç |
|---------|-----|----------------|
| Normal mesajlaşma | 3 | Mesaj gönderilir, Server'da görünür |
| Şifreli mesajlaşma | 4 | Mesaj şifreli gider, Server çözer |
| Timeout test | 1,2 | Server kapalıyken 3 retry sonra fail |
| Checksum test | - | Unit test: corrupted packet rejected |

---

## 7. Sık Karşılaşılan Hatalar

| Hata | Çözüm |
|------|-------|
| `No module named pytest` | `pip install pytest` |
| `PermissionError: Raw Socket` | Terminali **Yönetici** olarak çalıştır |
| `ModuleNotFoundError: cryptography` | `pip install -r requirements.txt` |
| `Connection refused (OBFS)` | Önce server'ı başlat |
| `OSError: Address already in use` | Port 5000 kullanan processi kapat |

---

## 8. Ekran Görüntüsü Önerileri

Demo/rapor için:
1. 2 terminal yan yana aç (server + client)
2. Mod 3 veya 4 seç
3. Mesaj gönder, `[GELEN]` yazısını yakala
4. Wireshark capture al (OBFS modu için)

---

## 9. Örnek Komut Satırı Kullanımı

```powershell
# Ortam kurulumu (bir kere)
cd "project04's files"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Test çalıştır
python -m pytest tests/ -v

# Server başlat (Terminal 1)
python server.py
# 3 seç

# Client başlat (Terminal 2)
python client.py  
# 3 seç
# Mesaj yaz: Hello World
# exit yazarak çık
```

---

## 10. Wireshark ile Test

Detaylı Wireshark test rehberi için: **WIRESHARK_TESTING.md**

### Hızlı Filtreler

| Mod | Wireshark Filter |
|-----|------------------|
| Default/Secure (Raw) | `ip.proto == 253` |
| OBFS/SecureOBFS (HTTP) | `tcp.port == 5000` |

### Capture Adımları
1. Wireshark aç → Loopback adapter seç
2. Filter uygula (yukarıdaki tabloya göre)
3. Server ve Client başlat
4. Mesaj gönder
5. Capture durdur ve kaydet

---

## 11. Test Argümanları (Opsiyonel)

> **Not:** Test kolaylığı için client/server'a argümanlar ekledim. Bunlar opsiyoneldir, varsayılan çalışma değişmez.

```powershell
# Verbose logging ile server
python server.py -m 3 --verbose

# Otomatik 5 mesaj gönder
python client.py -m 3 --auto-test 5 --verbose

# Paket kaybı simülasyonu (%50)
python server.py -m 3 --simulate-loss 50

# İstatistikleri göster
python client.py -m 3 --stats
```

**Tüm argümanlar:**
- `--mode, -m` : Mod seçimi (1/2/3/4)
- `--verbose, -v` : Detaylı log
- `--auto-test N` : N mesaj otomatik gönder
- `--simulate-loss %` : Paket kaybı simülasyonu
- `--stats` : Oturum sonu istatistik


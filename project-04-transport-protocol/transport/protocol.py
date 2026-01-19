"""
Transport Protokol Header Yapisi

Student: TOFIG VALIYEV
Student ID: 2020555303
Deliverable: Transport Protocol Module

Ders notlari:
- Raw socket kullaniyoruz, port numarasi yok
- Header'da Message Type, Seq, Length, Checksum olmali
- struct ile Big-Endian (!) format kullaniyoruz
- Week 11'deki MyL4Protocol.py ornegini baz aldim

Header Yapisi (10 byte):
| Version (1B) | Flags (1B) | Seq (1B) | Ack (1B) | Length (2B) | Checksum (2B) | Reserved (2B) |
"""

import struct

# Protokol versiyonu
PROTOCOL_VERSION = 1

# Flag degerleri (Hoca: DATA, ACK, CONTROL olmali)
FLAG_DATA = 0x01     # Normal veri paketi
FLAG_ACK = 0x02      # Onay paketi
FLAG_CONTROL = 0x04  # Kontrol mesaji

# Mesaj tipleri (geriye uyumluluk icin)
TYPE_REQ = 1  # Request
TYPE_RES = 2  # Response/ACK
TYPE_DATA = 3 # Veri

def calculate_checksum(data: bytes) -> int:
    """
    Basit 16-bit checksum.
    Tum byte'lari toplayip 16 bit mask uyguluyoruz.
    """
    total = 0
    for b in data:
        total += b
    return total & 0xFFFF

def build_packet(msg_type: int, seq: int, payload: bytes, ack_num: int = 0, flags: int = FLAG_DATA) -> bytes:
    """
    Paket olusturma fonksiyonu.
    
    Header (10 byte):
    - Version (1B): Protokol versiyonu
    - Flags (1B): DATA/ACK/CONTROL
    - Seq (1B): Sira numarasi (0-255)
    - Ack (1B): Onay numarasi
    - Length (2B): Payload uzunlugu
    - Checksum (2B): Hata kontrolu
    - Reserved (2B): Bos
    """
    version = PROTOCOL_VERSION
    length = len(payload)
    checksum = calculate_checksum(payload)
    reserved = 0
    
    # struct: ! = big-endian, B = 1 byte, H = 2 bytes
    header = struct.pack("!BBBBHHH",
                         version,    # B
                         flags,      # B
                         seq,        # B
                         ack_num,    # B
                         length,     # H
                         checksum,   # H
                         reserved)   # H
    
    return header + payload

def parse_packet(data: bytes):
    """
    Gelen paketi parse et.
    Doner: (version, flags, seq, ack, length, checksum, reserved, payload)
    """
    if len(data) < 10:
        raise ValueError("Paket cok kisa, header yok")
    
    version, flags, seq, ack_num, length, recv_checksum, reserved = struct.unpack("!BBBBHHH", data[:10])
    payload = data[10:]
    
    # Uzunluk kontrolu
    if len(payload) > length:
        payload = payload[:length]
    elif len(payload) < length:
        raise ValueError(f"Uzunluk hatasi: beklenen {length}, gelen {len(payload)}")
    
    # Checksum kontrolu
    calc_checksum = calculate_checksum(payload)
    if calc_checksum != recv_checksum:
        raise ValueError("Checksum hatasi")
    
    return version, flags, seq, ack_num, length, recv_checksum, reserved, payload

# Geriye uyumluluk
def build_packet_simple(msg_type: int, seq: int, payload: bytes) -> bytes:
    flags = FLAG_ACK if msg_type == TYPE_RES else FLAG_DATA
    return build_packet(msg_type, seq, payload, ack_num=0, flags=flags)

def parse_packet_simple(data: bytes):
    version, flags, seq, ack_num, length, checksum, reserved, payload = parse_packet(data)
    msg_type = TYPE_RES if flags & FLAG_ACK else TYPE_REQ
    return msg_type, seq, length, checksum, reserved, payload

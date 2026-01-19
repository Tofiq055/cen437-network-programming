"""
HTTPS Carrier (Taşıyıcı) Modülü

Student: TOFIG VALIYEV
Student ID: 2020555303
Deliverable: HTTPS Carrier Implementation

Ders notu: "Kendi kurye şirketinizi kuruyorsunuz, IP katmanı size kamyon veriyor"
Bu modül veriyi Raw Socket veya HTTPS üzerinden taşır.

Raw Socket: IP Protocol 253 ile direkt veri yollar
HTTPS: Flask sunucuya POST ile transport paketini gömer (OBFS modu)
"""

import socket
import sys
import random

# Sabitler
PROTO = 253  # Hoca: Windows için 253 veya 254 kullanın
SERVER_IP = "127.0.0.1"
SERVER_PORT_HTTPS = 5000

class Carrier:
    """Temel carrier sınıfı."""
    def send(self, data: bytes, dest):
        raise NotImplementedError
    
    def recv(self):
        raise NotImplementedError
    
    def close(self):
        pass

class RawSocketCarrier(Carrier):
    """
    Raw Socket ile veri taşıma.
    Hoca: IP header'ı strip etmemiz lazım.
    """
    # Test için global simulate loss rate (varsayılan 0 = kapalı)
    simulate_loss_rate = 0
    
    def __init__(self, is_server=False):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, PROTO)
            self.sock.bind(("0.0.0.0", 0))
            self.sock.settimeout(0.1)
        except PermissionError:
            print("HATA: Raw Socket için Admin yetkisi lazım!")
            raise
    
    def send(self, data: bytes, dest):
        try:
            self.sock.sendto(data, (dest[0], 0))
        except OSError as e:
            print(f"Gönderme hatası: {e}")
    
    def recv(self):
        """IP header'ı strip edip payload döner."""
        try:
            packet, addr = self.sock.recvfrom(65535)
            
            # Test için paket kaybı simülasyonu (ACK gönderilmeden ÖNCE drop!)
            if RawSocketCarrier.simulate_loss_rate > 0:
                if random.randint(1, 100) <= RawSocketCarrier.simulate_loss_rate:
                    print(f"[SIMULATE] Packet dropped (loss rate: {RawSocketCarrier.simulate_loss_rate}%)")
                    return None, None  # Paket "kayboldu"
            
            # IP header strip
            v_ihl = packet[0]
            ihl = v_ihl & 0x0F
            ip_header_len = ihl * 4
            
            payload = packet[ip_header_len:]
            return payload, addr
            
        except socket.timeout:
            return None, None
        except OSError:
            return None, None
    
    def close(self):
        if hasattr(self, 'sock'):
            self.sock.close()

class HttpCarrierClient(Carrier):
    """
    HTTPS üzerinden veri taşıma (OBFS modu).
    Transport paketini HTTP POST body'sine gömüyoruz.
    """
    def __init__(self, server_url):
        self.server_url = server_url
        self.session = None
        self.response_buffer = []
        try:
            import requests
            self.session = requests.Session()
            self.session.verify = False  # Self-signed sertifika için
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        except ImportError:
            print("Hata: requests kütüphanesi yok!")
    
    def send(self, data: bytes, dest=None):
        """Transport paketini HTTP POST ile gönder."""
        try:
            response = self.session.post(self.server_url + "/data", data=data)
            if response.status_code == 200 and response.content:
                self.response_buffer.append(response.content)
        except Exception as e:
            print(f"HTTP Gönderme Hatası: {e}")
    
    def recv(self):
        """POST cevabından gelen ACK'ı dön."""
        if self.response_buffer:
            return self.response_buffer.pop(0), (SERVER_IP, SERVER_PORT_HTTPS)
        return None, None
    
    def close(self):
        if self.session:
            self.session.close()

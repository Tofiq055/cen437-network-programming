"""
Guvenilir Veri Transferi (Reliable Data Transfer)

Student: TOFIG VALIYEV
Student ID: 2020555303
Deliverable: Transport Protocol Module

Ders notlari:
- Stop-and-Wait ARQ kullaniyoruz
- Timeout + Retransmission olmali
- tp_send() ve tp_recv() API olmali
- Uygulama katmani raw socket gormemeli

Week 11 orneklerini baz aldim.
"""

import time

from .protocol import build_packet, parse_packet, FLAG_DATA, FLAG_ACK

# Modlar
MODE_DEFAULT = "default"        # Raw socket, sifresiz
MODE_SECURE = "secure"          # Raw socket, sifreli
MODE_OBFS = "obfs"              # HTTPS, sifresiz
MODE_SECURE_OBFS = "secure_obfs"  # HTTPS, sifreli

# Global transport instance'lari
_transport_instances = {}

class ReliableTransport:
    """
    Stop-and-Wait ARQ ile guvenilir transfer.
    Gonder, ACK bekle, gelmezse tekrar gonder.
    """
    def __init__(self, carrier, is_server=False):
        self.carrier = carrier
        self.is_server = is_server
        self.seq_num = 0
        self.last_received_seq = -1
        self.timeout = 2.0  # saniye
        self.max_retries = 3
        self.retransmission_count = 0  # Retransmission sayaci
    
    def send_reliable(self, data: bytes, dest) -> bool:
        """Veriyi gonder ve ACK bekle."""
        self.seq_num = (self.seq_num + 1) % 256
        current_seq = self.seq_num
        
        packet = build_packet(msg_type=1, seq=current_seq, payload=data, ack_num=0, flags=FLAG_DATA)
        
        for attempt in range(self.max_retries):
            self.carrier.send(packet, dest)
            
            start = time.time()
            while time.time() - start < self.timeout:
                recv_data, src_addr = self.carrier.recv()
                
                if recv_data:
                    try:
                        ver, flags, seq, ack, length, cksum, reserved, payload = parse_packet(recv_data)
                        if (flags & FLAG_ACK) and ack == current_seq:
                            return True
                    except ValueError:
                        continue
            
            print(f"Timeout (seq={current_seq}), deneme {attempt+1}/{self.max_retries}")
            self.retransmission_count += 1
        
        print("Gonderme basarisiz")
        return False
    
    def recv_reliable(self):
        """Veri al, checksum kontrol et, ACK gonder."""
        while True:
            recv_data, src_addr = self.carrier.recv()
            
            if not recv_data:
                continue
            
            try:
                ver, flags, seq, ack, length, cksum, reserved, payload = parse_packet(recv_data)
                
                if flags & FLAG_DATA:
                    is_duplicate = (seq == self.last_received_seq)
                    
                    ack_packet = build_packet(msg_type=2, seq=0, payload=b"", ack_num=seq, flags=FLAG_ACK)
                    if src_addr:
                        self.carrier.send(ack_packet, src_addr)
                    
                    if is_duplicate:
                        continue
                    
                    self.last_received_seq = seq
                    return payload, src_addr
                    
            except ValueError as e:
                print(f"Paket hatasi: {e}")
                continue
    
    def close(self):
        if hasattr(self.carrier, 'close'):
            self.carrier.close()

def _get_carrier(mode: str, is_server: bool, server_url: str = None):
    """Mod'a gore carrier olustur (internal)."""
    from https_carrier import RawSocketCarrier, HttpCarrierClient, SERVER_IP, SERVER_PORT_HTTPS
    
    if mode in [MODE_DEFAULT, MODE_SECURE]:
        return RawSocketCarrier(is_server=is_server)
    elif mode in [MODE_OBFS, MODE_SECURE_OBFS]:
        if is_server:
            return None
        else:
            url = server_url or f"http://{SERVER_IP}:{SERVER_PORT_HTTPS}"
            return HttpCarrierClient(url)
    else:
        raise ValueError(f"Bilinmeyen mod: {mode}")

def _get_security(mode: str):
    """Mod'a gore sifreleme context'i olustur."""
    if mode in [MODE_SECURE, MODE_SECURE_OBFS]:
        from application.security import SimpleAES
        return SimpleAES()
    return None

# ==============================================
# PUBLIC API
# ==============================================

def tp_init(mode: str, is_server: bool = False, server_url: str = None) -> str:
    """Transport baslatir. Session ID doner."""
    import uuid
    session_id = str(uuid.uuid4())[:8]
    
    carrier = _get_carrier(mode, is_server, server_url)
    security = _get_security(mode)
    
    transport = ReliableTransport(carrier, is_server) if carrier else None
    
    _transport_instances[session_id] = {
        "transport": transport,
        "security": security,
        "mode": mode,
        "is_server": is_server
    }
    
    return session_id

def tp_send(session_id: str, data: bytes, destination=None) -> bool:
    """Veri gonder. ACK bekler."""
    if session_id not in _transport_instances:
        raise ValueError("Gecersiz session_id")
    
    instance = _transport_instances[session_id]
    transport = instance["transport"]
    security = instance["security"]
    
    if security:
        data = security.encrypt(data)
    
    return transport.send_reliable(data, destination)

def tp_recv(session_id: str):
    """Veri al. (data, source, meta) doner."""
    if session_id not in _transport_instances:
        raise ValueError("Gecersiz session_id")
    
    instance = _transport_instances[session_id]
    transport = instance["transport"]
    security = instance["security"]
    
    data, source = transport.recv_reliable()
    
    if security and data:
        try:
            data = security.decrypt(data)
        except ValueError as e:
            print(f"Sifre cozme hatasi: {e}")
            data = None
    
    return data, source, {"mode": instance["mode"]}

def tp_close(session_id: str):
    """Session'i kapat."""
    if session_id in _transport_instances:
        instance = _transport_instances.pop(session_id)
        if instance["transport"]:
            instance["transport"].close()

def tp_get_retransmissions(session_id: str) -> int:
    """Retransmission sayisini doner (test/istatistik icin)"""
    if session_id not in _transport_instances:
        return 0
    transport = _transport_instances[session_id]["transport"]
    if transport:
        return transport.retransmission_count
    return 0

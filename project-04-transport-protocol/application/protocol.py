"""
Uygulama Katmani Protokolu

Student: TOFIG VALIYEV
Student ID: 2020555303
Deliverable: Application Protocol Module

Ders notlari:
- Mesaj tipleri: HELLO, MODE_SELECT, MSG, ERROR
- Basit state machine olmali
- JSON formatinda serialize ediyoruz

Bu katman transport katmaninin ustunde calisir.
"""

import json

# Mesaj Tipleri
MSG_HELLO = 1        # Baglanti baslangici
MSG_HELLO_ACK = 2    # Baglanti onay
MSG_MODE_SELECT = 3  # Mod secimi
MSG_MODE_ACK = 4     # Mod onay
MSG_DATA = 5         # Normal mesaj
MSG_DATA_ACK = 6     # Mesaj onay
MSG_ERROR = 7        # Hata
MSG_BYE = 8          # Baglanti sonu

MSG_NAMES = {
    MSG_HELLO: "HELLO",
    MSG_HELLO_ACK: "HELLO_ACK",
    MSG_MODE_SELECT: "MODE_SELECT",
    MSG_MODE_ACK: "MODE_ACK",
    MSG_DATA: "DATA",
    MSG_DATA_ACK: "DATA_ACK",
    MSG_ERROR: "ERROR",
    MSG_BYE: "BYE"
}

# State Machine Durumlari
STATE_INIT = 0
STATE_HELLO_SENT = 1
STATE_CONNECTED = 2
STATE_MODE_SENT = 3
STATE_READY = 4
STATE_TERMINATED = 5

STATE_NAMES = {
    STATE_INIT: "INIT",
    STATE_HELLO_SENT: "HELLO_SENT",
    STATE_CONNECTED: "CONNECTED",
    STATE_MODE_SENT: "MODE_SENT",
    STATE_READY: "READY",
    STATE_TERMINATED: "TERMINATED"
}

class AppMessage:
    """Uygulama mesaji. JSON formatinda serialize ediliyor."""
    def __init__(self, msg_type: int, payload: str = "", extra: dict = None):
        self.msg_type = msg_type
        self.payload = payload
        self.extra = extra or {}
    
    def to_bytes(self) -> bytes:
        data = {"type": self.msg_type, "payload": self.payload, "extra": self.extra}
        return json.dumps(data).encode('utf-8')
    
    @staticmethod
    def from_bytes(data: bytes) -> 'AppMessage':
        try:
            obj = json.loads(data.decode('utf-8'))
            return AppMessage(obj.get("type", MSG_ERROR), obj.get("payload", ""), obj.get("extra", {}))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return AppMessage(MSG_ERROR, "Parse hatasi")
    
    def __repr__(self):
        type_name = MSG_NAMES.get(self.msg_type, f"UNKNOWN({self.msg_type})")
        return f"AppMessage({type_name}, '{self.payload[:20]}...')"

class ConnectionState:
    """Baglanti durumu takibi (State Machine)."""
    def __init__(self):
        self.state = STATE_INIT
        self.mode = "default"
        self.session_id = None
    
    def get_state_name(self):
        return STATE_NAMES.get(self.state, "UNKNOWN")
    
    def can_send_data(self):
        return self.state == STATE_READY
    
    def handle_hello_sent(self):
        if self.state == STATE_INIT:
            self.state = STATE_HELLO_SENT
            return True
        return False
    
    def handle_hello_received(self):
        if self.state == STATE_INIT:
            self.state = STATE_CONNECTED
            return True
        return False
    
    def handle_hello_ack(self):
        if self.state == STATE_HELLO_SENT:
            self.state = STATE_CONNECTED
            return True
        return False
    
    def handle_mode_selected(self, mode: str):
        if self.state == STATE_CONNECTED:
            self.mode = mode
            self.state = STATE_MODE_SENT
            return True
        return False
    
    def handle_mode_ack(self):
        if self.state in [STATE_MODE_SENT, STATE_CONNECTED]:
            self.state = STATE_READY
            return True
        return False
    
    def handle_bye(self):
        self.state = STATE_TERMINATED
        return True

# Yardimci fonksiyonlar
def create_hello_message() -> bytes:
    return AppMessage(MSG_HELLO, "hello").to_bytes()

def create_hello_ack() -> bytes:
    return AppMessage(MSG_HELLO_ACK, "hello_ack").to_bytes()

def create_mode_select(mode: str) -> bytes:
    return AppMessage(MSG_MODE_SELECT, mode).to_bytes()

def create_mode_ack() -> bytes:
    return AppMessage(MSG_MODE_ACK, "ok").to_bytes()

def create_data_message(text: str) -> bytes:
    return AppMessage(MSG_DATA, text).to_bytes()

def create_error_message(error: str) -> bytes:
    return AppMessage(MSG_ERROR, error).to_bytes()

def create_bye_message() -> bytes:
    return AppMessage(MSG_BYE, "bye").to_bytes()

def parse_app_message(data: bytes) -> AppMessage:
    return AppMessage.from_bytes(data)

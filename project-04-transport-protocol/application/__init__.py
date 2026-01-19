"""
Uygulama Protokol Modulu

Bu modul uygulama katmanini icerir:
- protocol.py: Mesaj tipleri, state machine
- security.py: Sifreleme (AES, XOR, Base64)

Hoca notu: "Mesaj tipleri tanimlanmali: HELLO, MSG, ERROR vs."
"""

from .protocol import (
    AppMessage, ConnectionState,
    MSG_HELLO, MSG_HELLO_ACK, MSG_MODE_SELECT, MSG_MODE_ACK,
    MSG_DATA, MSG_DATA_ACK, MSG_ERROR, MSG_BYE,
    MSG_NAMES, STATE_NAMES,
    STATE_INIT, STATE_HELLO_SENT, STATE_CONNECTED, STATE_MODE_SENT,
    STATE_READY, STATE_TERMINATED,
    create_hello_message, create_hello_ack, create_mode_select,
    create_mode_ack, create_data_message, create_error_message,
    create_bye_message, parse_app_message
)

from .security import (
    SimpleAES, SecurityPipeline,
    xor_encode, xor_decode, base64_encode, base64_decode
)

__all__ = [
    # Protocol
    'AppMessage', 'ConnectionState',
    'MSG_HELLO', 'MSG_HELLO_ACK', 'MSG_MODE_SELECT', 'MSG_MODE_ACK',
    'MSG_DATA', 'MSG_DATA_ACK', 'MSG_ERROR', 'MSG_BYE',
    'MSG_NAMES', 'STATE_NAMES',
    'STATE_INIT', 'STATE_HELLO_SENT', 'STATE_CONNECTED', 'STATE_MODE_SENT',
    'STATE_READY', 'STATE_TERMINATED',
    'create_hello_message', 'create_hello_ack', 'create_mode_select',
    'create_mode_ack', 'create_data_message', 'create_error_message',
    'create_bye_message', 'parse_app_message',
    # Security
    'SimpleAES', 'SecurityPipeline',
    'xor_encode', 'xor_decode', 'base64_encode', 'base64_decode'
]

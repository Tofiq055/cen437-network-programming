"""
Transport Protokol Modulu

Bu modul transport katmanini icerir:
- protocol.py: Header yapisi, checksum, paket olusturma/parse
- reliable.py: Stop-and-Wait ARQ, guvenilir transfer

Hoca notu: "Raw socket kullanimi ve header yapisi burada"
"""

from .protocol import (
    build_packet, parse_packet, calculate_checksum,
    build_packet_simple, parse_packet_simple,
    PROTOCOL_VERSION, FLAG_DATA, FLAG_ACK, FLAG_CONTROL,
    TYPE_REQ, TYPE_RES, TYPE_DATA
)

from .reliable import (
    ReliableTransport,
    tp_init, tp_send, tp_recv, tp_close, tp_get_retransmissions,
    MODE_DEFAULT, MODE_SECURE, MODE_OBFS, MODE_SECURE_OBFS
)

__all__ = [
    # Protocol
    'build_packet', 'parse_packet', 'calculate_checksum',
    'build_packet_simple', 'parse_packet_simple',
    'PROTOCOL_VERSION', 'FLAG_DATA', 'FLAG_ACK', 'FLAG_CONTROL',
    'TYPE_REQ', 'TYPE_RES', 'TYPE_DATA',
    # Reliable Transport
    'ReliableTransport',
    'tp_init', 'tp_send', 'tp_recv', 'tp_close', 'tp_get_retransmissions',
    'MODE_DEFAULT', 'MODE_SECURE', 'MODE_OBFS', 'MODE_SECURE_OBFS'
]

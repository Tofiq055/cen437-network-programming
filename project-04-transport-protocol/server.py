"""
CEN437 Project 04 - Server

Student: TOFIG VALIYEV
Student ID: 2020555303
Deliverable: Server Program

Enhanced with:
- Verbose logging (--verbose)
- Packet loss simulation (--simulate-loss)
- Corruption simulation (--simulate-corruption)
- Configurable port (--port)
- Statistics tracking (--stats)
"""

import sys
import argparse
import time
import random
from datetime import datetime
from flask import Flask, request

# Transport API
from transport import tp_init, tp_recv, tp_close
from transport import MODE_DEFAULT, MODE_SECURE, MODE_OBFS, MODE_SECURE_OBFS

# Application protocol
from application.protocol import (
    parse_app_message, create_hello_ack, create_mode_ack,
    MSG_HELLO, MSG_MODE_SELECT, MSG_DATA, MSG_BYE, MSG_ERROR
)

# Protocol functions
from transport.protocol import parse_packet, build_packet, FLAG_DATA, FLAG_ACK

# Security
from application.security import SimpleAES

# Global stats
stats = {
    "packets_received": 0,
    "packets_processed": 0,
    "checksum_errors": 0,
    "decryption_errors": 0,
    "dropped_packets": 0,
    "start_time": None
}

# Global settings
verbose_mode = False
simulate_loss = 0
simulate_corruption = 0

def log(message: str, level: str = "INFO"):
    """Verbose logging with timestamp"""
    if verbose_mode:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] [SERVER] [{level}] {message}")

def get_mode_from_choice(choice: str) -> str:
    modes = {
        '1': MODE_DEFAULT,
        '2': MODE_SECURE,
        '3': MODE_OBFS,
        '4': MODE_SECURE_OBFS,
        'default': MODE_DEFAULT,
        'secure': MODE_SECURE,
        'obfs': MODE_OBFS,
        'secure_obfs': MODE_SECURE_OBFS
    }
    return modes.get(choice.lower(), MODE_DEFAULT)

def get_mode_display(mode: str) -> str:
    names = {
        MODE_DEFAULT: "DEFAULT",
        MODE_SECURE: "SECURE",
        MODE_OBFS: "OBFS",
        MODE_SECURE_OBFS: "SECURE_OBFS"
    }
    return names.get(mode, "UNKNOWN")

def simulate_packet_loss_check() -> bool:
    """Returns True if packet should be dropped"""
    global simulate_loss
    if simulate_loss <= 0:
        return False
    return random.randint(1, 100) <= simulate_loss

def print_stats():
    """Print session statistics"""
    global stats
    duration = time.time() - stats["start_time"] if stats["start_time"] else 0
    
    print("\n" + "=" * 40)
    print("       SERVER STATISTICS")
    print("=" * 40)
    print(f"  Packets Received:  {stats['packets_received']}")
    print(f"  Packets Processed: {stats['packets_processed']}")
    print(f"  Checksum Errors:   {stats['checksum_errors']}")
    print(f"  Decryption Errors: {stats['decryption_errors']}")
    print(f"  Dropped (Simul.):  {stats['dropped_packets']}")
    print(f"  Duration:          {duration:.2f} seconds")
    print("=" * 40)

def run_raw_mode(mode: str, args):
    """Raw socket mode (Default and Secure)"""
    global stats, verbose_mode, simulate_loss
    
    # Carrier'da paket kaybi simulasyonu ayarla (RAW mod icin)
    from https_carrier import RawSocketCarrier
    RawSocketCarrier.simulate_loss_rate = simulate_loss
    
    mode_display = get_mode_display(mode)
    print(f"[{mode_display}] Server starting in RAW mode (Proto 253)...")
    
    if simulate_loss > 0:
        print(f"[SIMULATE] Packet loss enabled: {simulate_loss}% (at carrier level)")
    
    security_ctx = None
    if mode == MODE_SECURE:
        security_ctx = SimpleAES()
        log("Encryption enabled (AES-GCM)")
    
    try:
        session_id = tp_init(mode, is_server=True)
        log(f"Transport initialized (session: {session_id})")
    except Exception as e:
        print(f"Initialization error: {e}")
        return
    
    stats["start_time"] = time.time()
    
    print(f"\n--- [{mode_display}] Waiting for Messages ---")
    print("Press Ctrl+C to exit.")
    print("-" * 30)
    
    try:
        while True:
            data, source, meta = tp_recv(session_id)
            
            if data:
                stats["packets_received"] += 1
                
                # Simulate loss
                if simulate_packet_loss_check():
                    log(f"[DROP] Simulating packet loss", "SIMULATE")
                    stats["dropped_packets"] += 1
                    continue
                
                try:
                    app_msg = parse_app_message(data)
                    stats["packets_processed"] += 1
                    
                    if app_msg.msg_type == MSG_DATA:
                        log(f"Received DATA: seq=?, payload=\"{app_msg.payload[:30]}...\"")
                        print(f"[{mode_display}] [RECEIVED]: {app_msg.payload}")
                    elif app_msg.msg_type == MSG_BYE:
                        log("Received BYE from client")
                        print(f"[{mode_display}] [Client disconnected]")
                    elif app_msg.msg_type == MSG_HELLO:
                        log("Received HELLO")
                        print(f"[{mode_display}] [HELLO received]")
                    else:
                        log(f"Received message type {app_msg.msg_type}")
                        print(f"[{mode_display}] [TYPE {app_msg.msg_type}]: {app_msg.payload}")
                        
                except Exception as e:
                    log(f"Parse error: {e}", "ERROR")
                    print(f"[{mode_display}] [RAW DATA]: {data[:50]}...")
    
    except KeyboardInterrupt:
        print("\nShutting down...")
    
    finally:
        tp_close(session_id)
        if args.stats:
            print_stats()
        print("Server stopped.")

def run_obfs_mode(mode: str, args):
    """HTTPS OBFS mode (Flask-based)"""
    global stats, verbose_mode, simulate_loss
    
    mode_display = get_mode_display(mode)
    print(f"[{mode_display}] Server starting in OBFS mode (Flask Port {args.port})...")
    
    security_ctx = None
    if mode == MODE_SECURE_OBFS:
        security_ctx = SimpleAES()
        log("Encryption enabled (AES-GCM)")
    
    app = Flask(__name__)
    stats["start_time"] = time.time()
    
    @app.route('/data', methods=['POST'])
    def handle_data():
        """Handle incoming transport packets"""
        global stats
        raw_packet = request.data
        stats["packets_received"] += 1
        
        log(f"HTTP POST /data received: {len(raw_packet)} bytes")
        
        # Simulate loss
        if simulate_packet_loss_check():
            log(f"[DROP] Simulating packet loss", "SIMULATE")
            stats["dropped_packets"] += 1
            return "Dropped", 503
        
        try:
            # Parse transport header
            ver, flags, seq, ack, length, cksum, reserved, payload = parse_packet(raw_packet)
            log(f"Parsed packet: seq={seq}, flags={flags:#x}, len={length}, checksum={cksum:#x}")
            
            # Only process DATA packets
            if not (flags & FLAG_DATA):
                log("Not a DATA packet, ignoring", "WARN")
                return "Invalid packet type", 400
            
            # Decrypt if needed
            if security_ctx:
                try:
                    payload = security_ctx.decrypt(payload)
                    log(f"Decrypted payload: {len(payload)} bytes")
                except Exception as e:
                    log(f"Decryption error: {e}", "ERROR")
                    stats["decryption_errors"] += 1
                    return "Decryption error", 400
            
            # Parse application message
            try:
                app_msg = parse_app_message(payload)
                stats["packets_processed"] += 1
                
                if app_msg.msg_type == MSG_DATA:
                    log(f"Message content: \"{app_msg.payload[:50]}...\"")
                    print(f"[{mode_display}] [RECEIVED]: {app_msg.payload}")
                elif app_msg.msg_type == MSG_BYE:
                    log("Client sent BYE")
                    print(f"[{mode_display}] [Client disconnected]")
                else:
                    log(f"Message type: {app_msg.msg_type}")
                    print(f"[{mode_display}] [TYPE {app_msg.msg_type}]: {app_msg.payload}")
                    
            except Exception as e:
                log(f"App message parse error: {e}", "WARN")
                print(f"[{mode_display}] [RAW]: {payload[:50]}...")
            
            # Build and return ACK
            ack_packet = build_packet(msg_type=2, seq=0, payload=b"", ack_num=seq, flags=FLAG_ACK)
            log(f"Sending ACK: ack_num={seq}")
            
            return ack_packet, 200
            
        except ValueError as e:
            log(f"Packet parse error: {e}", "ERROR")
            stats["checksum_errors"] += 1
            return f"Invalid packet: {e}", 400
    
    @app.route('/health', methods=['GET'])
    def health():
        return "OK", 200
    
    @app.route('/stats', methods=['GET'])
    def get_stats():
        """Return server statistics as JSON"""
        return {
            "packets_received": stats["packets_received"],
            "packets_processed": stats["packets_processed"],
            "checksum_errors": stats["checksum_errors"],
            "decryption_errors": stats["decryption_errors"],
            "dropped_packets": stats["dropped_packets"],
            "uptime": time.time() - stats["start_time"] if stats["start_time"] else 0
        }
    
    print(f"\n--- [{mode_display}] HTTPS Server Running ---")
    
    # SSL context - HTTPS varsayilan, --no-ssl ile HTTP (test icin)
    if args.no_ssl:
        print(f"[WARNING] Running in HTTP mode (testing only)")
        print(f"Endpoint: http://127.0.0.1:{args.port}/data")
        ssl_ctx = None
    else:
        print(f"Endpoint: https://127.0.0.1:{args.port}/data")
        # Gercek sertifika dosyalari kullan (Wireshark TLS gorebilsin)
        import os
        cert_path = os.path.join(os.path.dirname(__file__), 'cert.pem')
        key_path = os.path.join(os.path.dirname(__file__), 'key.pem')
        if os.path.exists(cert_path) and os.path.exists(key_path):
            print("Using self-signed certificate (cert.pem, key.pem)")
            ssl_ctx = (cert_path, key_path)
        else:
            print("Using self-signed certificate (adhoc)")
            ssl_ctx = 'adhoc'
    
    print("Press Ctrl+C to exit.")
    print("-" * 30)
    
    # Run Flask with SSL (HTTPS) or without (HTTP for testing)
    app.run(host='0.0.0.0', port=args.port, debug=False, threaded=True, ssl_context=ssl_ctx)

def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='CEN437 Project 04 - Server')
    
    parser.add_argument('--mode', '-m', type=str, default=None,
                        choices=['1', '2', '3', '4', 'default', 'secure', 'obfs', 'secure_obfs'],
                        help='Operation mode (1=Default, 2=Secure, 3=OBFS, 4=SecureOBFS)')
    
    parser.add_argument('--port', '-p', type=int, default=5000,
                        help='Server port (default: 5000)')
    
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose logging')
    
    parser.add_argument('--simulate-loss', type=int, default=0,
                        help='Packet loss simulation percentage (0-100)')
    
    parser.add_argument('--simulate-corruption', type=int, default=0,
                        help='Packet corruption simulation percentage (0-100)')
    
    parser.add_argument('--stats', action='store_true',
                        help='Show statistics on exit')
    
    parser.add_argument('--no-ssl', action='store_true',
                        help='Use HTTP instead of HTTPS (for testing only)')
    
    return parser.parse_args()

def main():
    global verbose_mode, simulate_loss, simulate_corruption
    
    args = parse_args()
    verbose_mode = args.verbose
    simulate_loss = args.simulate_loss
    simulate_corruption = args.simulate_corruption
    
    print("=" * 40)
    print("  CEN437 Project 04 - Server")
    print("=" * 40)
    
    # Mode selection
    if args.mode:
        mode = get_mode_from_choice(args.mode)
    else:
        print("\nMode Selection:")
        print("1. Default (Raw Socket, No Encryption)")
        print("2. Secure (Raw Socket, AES Encrypted)")
        print("3. OBFS (HTTPS, No Encryption)")
        print("4. Secure OBFS (HTTPS, AES Encrypted)")
        
        choice = input("\nSelect mode (1-4): ").strip()
        if choice not in ['1', '2', '3', '4']:
            print("Invalid selection!")
            return
        mode = get_mode_from_choice(choice)
    
    mode_display = get_mode_display(mode)
    print(f"\n[{mode_display}] Selected mode: {mode}")
    
    if simulate_loss > 0:
        print(f"[SIMULATION] Packet loss: {simulate_loss}%")
    
    if mode in [MODE_DEFAULT, MODE_SECURE]:
        run_raw_mode(mode, args)
    else:
        run_obfs_mode(mode, args)

if __name__ == "__main__":
    main()

"""
CEN437 Project 04 - Client

Student: TOFIG VALIYEV
Student ID: 2020555303
Deliverable: Client Program

Enhanced with:
- Verbose logging (--verbose)
- Packet loss simulation (--simulate-loss)
- Corruption simulation (--simulate-corruption)
- Auto-test mode (--auto-test)
- Configurable timeout (--timeout)
- Statistics tracking (--stats)
"""

import sys
import argparse
import time
import random
from datetime import datetime

from transport import tp_init, tp_send, tp_recv, tp_close, tp_get_retransmissions
from transport import MODE_DEFAULT, MODE_SECURE, MODE_OBFS, MODE_SECURE_OBFS
from application.protocol import (
    create_hello_message, create_mode_select, create_data_message, 
    create_bye_message, parse_app_message, 
    MSG_HELLO_ACK, MSG_MODE_ACK, MSG_DATA, MSG_ERROR,
    ConnectionState
)

SERVER_IP = "127.0.0.1"

# Global stats
stats = {
    "packets_sent": 0,
    "packets_received": 0,
    "retransmissions": 0,
    "timeouts": 0,
    "start_time": None,
    "end_time": None
}

def log(message: str, verbose: bool = True, level: str = "INFO"):
    """Verbose logging with timestamp"""
    if verbose:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        print(f"[{timestamp}] [CLIENT] [{level}] {message}")

def get_mode_from_choice(choice: str) -> str:
    """Kullanici secimini mod string'ine cevir"""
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
    """Mode display name"""
    names = {
        MODE_DEFAULT: "DEFAULT",
        MODE_SECURE: "SECURE",
        MODE_OBFS: "OBFS",
        MODE_SECURE_OBFS: "SECURE_OBFS"
    }
    return names.get(mode, "UNKNOWN")

def simulate_packet_loss(loss_rate: int) -> bool:
    """Returns True if packet should be dropped"""
    if loss_rate <= 0:
        return False
    return random.randint(1, 100) <= loss_rate

def simulate_corruption(data: bytes, rate: int) -> bytes:
    """Randomly corrupt data"""
    if rate <= 0 or random.randint(1, 100) > rate:
        return data
    
    # Flip a random byte
    data_array = bytearray(data)
    if len(data_array) > 0:
        idx = random.randint(0, len(data_array) - 1)
        data_array[idx] ^= 0xFF
    return bytes(data_array)

def print_stats(session_id=None):
    """Print session statistics"""
    global stats
    if stats["start_time"] and stats["end_time"]:
        duration = stats["end_time"] - stats["start_time"]
    else:
        duration = 0
    
    # Transport katmanindan gercek retransmission sayisini al
    if session_id:
        retrans = tp_get_retransmissions(session_id)
    else:
        retrans = stats['retransmissions']
    
    print("\n" + "=" * 40)
    print("       SESSION STATISTICS")
    print("=" * 40)
    print(f"  Packets Sent:      {stats['packets_sent']}")
    print(f"  Packets Received:  {stats['packets_received']}")
    print(f"  Retransmissions:   {retrans}")
    print(f"  Timeouts:          {stats['timeouts']}")
    print(f"  Duration:          {duration:.2f} seconds")
    if stats['packets_sent'] > 0:
        success_rate = (stats['packets_received']) / stats['packets_sent'] * 100
        print(f"  Success Rate:      {success_rate:.1f}%")
    print("=" * 40)

def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='CEN437 Project 04 - Client')
    
    parser.add_argument('--mode', '-m', type=str, default=None,
                        choices=['1', '2', '3', '4', 'default', 'secure', 'obfs', 'secure_obfs'],
                        help='Operation mode (1=Default, 2=Secure, 3=OBFS, 4=SecureOBFS)')
    
    parser.add_argument('--server', '-s', type=str, default=SERVER_IP,
                        help='Server IP address')
    
    parser.add_argument('--port', '-p', type=int, default=5000,
                        help='Server port (default: 5000)')
    
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose logging')
    
    parser.add_argument('--timeout', '-t', type=float, default=2.0,
                        help='ACK timeout in seconds (default: 2.0)')
    
    parser.add_argument('--simulate-loss', type=int, default=0,
                        help='Packet loss simulation percentage (0-100)')
    
    parser.add_argument('--simulate-corruption', type=int, default=0,
                        help='Packet corruption simulation percentage (0-100)')
    
    parser.add_argument('--auto-test', type=int, default=0,
                        help='Automatically send N test messages')
    
    parser.add_argument('--message-interval', type=float, default=1.0,
                        help='Interval between auto-test messages (seconds)')
    
    parser.add_argument('--stats', action='store_true',
                        help='Show statistics at end of session')
    
    parser.add_argument('--client-id', type=str, default='Client1',
                        help='Client identifier for multi-client testing')
    
    parser.add_argument('--no-ssl', action='store_true',
                        help='Use HTTP instead of HTTPS (for testing only)')
    
    return parser.parse_args()

def main():
    global stats
    args = parse_args()
    verbose = args.verbose
    
    print("=" * 40)
    print("  CEN437 Project 04 - Client")
    print("=" * 40)
    
    # Mode selection (from args or interactive)
    if args.mode:
        mode = get_mode_from_choice(args.mode)
    else:
        print("\nMod Secimi:")
        print("1. Default (Raw Socket, Sifresiz)")
        print("2. Secure (Raw Socket, AES Sifreli)")
        print("3. OBFS (HTTPS, Sifresiz)")
        print("4. Secure OBFS (HTTPS, AES Sifreli)")
        
        choice = input("\nMod secin (1-4): ").strip()
        if choice not in ['1', '2', '3', '4']:
            print("Gecersiz secim!")
            return
        mode = get_mode_from_choice(choice)
    
    mode_display = get_mode_display(mode)
    print(f"\n[{mode_display}] Selected mode: {mode}")
    
    if args.simulate_loss > 0:
        print(f"[SIMULATION] Packet loss: {args.simulate_loss}%")
    if args.simulate_corruption > 0:
        print(f"[SIMULATION] Packet corruption: {args.simulate_corruption}%")
    
    # Destination setup
    if mode in [MODE_DEFAULT, MODE_SECURE]:
        dest = (args.server, 0)
        server_url = None
    else:
        dest = None
        # HTTPS varsayilan, --no-ssl ile HTTP (test amacli)
        protocol = "http" if args.no_ssl else "https"
        server_url = f"{protocol}://{args.server}:{args.port}"
        
        if args.no_ssl:
            print(f"[WARNING] Using HTTP (testing only)")
        else:
            print(f"[INFO] Using HTTPS with self-signed certificate")
    
    # Transport initialization
    try:
        session_id = tp_init(mode, is_server=False, server_url=server_url)
        log(f"Transport initialized (session: {session_id})", verbose)
    except Exception as e:
        print(f"Initialization error: {e}")
        return
    
    # State machine
    state = ConnectionState()
    state.state = 4  # READY (handshake bypass for demo)
    
    stats["start_time"] = time.time()
    
    print(f"\n--- [{mode_display}] Messaging Started ---")
    print("Type message, 'exit' to quit.")
    print("-" * 30)
    
    try:
        # Auto-test mode
        if args.auto_test > 0:
            log(f"Starting auto-test: {args.auto_test} messages", verbose)
            for i in range(1, args.auto_test + 1):
                msg = f"Test message {i}"
                
                if simulate_packet_loss(args.simulate_loss):
                    log(f"[DROP] Simulating packet loss: message {i}", verbose, "SIMULATE")
                    continue
                
                app_data = create_data_message(msg)
                app_data = simulate_corruption(app_data, args.simulate_corruption)
                
                log(f"Sending: seq={i}, data=\"{msg}\"", verbose)
                success = tp_send(session_id, app_data, dest)
                stats["packets_sent"] += 1
                
                if success:
                    log(f"[ACK] Message {i} acknowledged", verbose)
                    stats["packets_received"] += 1
                else:
                    log(f"[TIMEOUT] Message {i} failed after retries", verbose, "WARN")
                    stats["timeouts"] += 1
                
                time.sleep(args.message_interval)
            
            print(f"\n[AUTO-TEST] Completed {args.auto_test} messages")
        
        else:
            # Interactive mode
            while True:
                msg = input(f"[{args.client_id}] You: ")
                
                if msg.lower() == 'exit':
                    bye_data = create_bye_message()
                    tp_send(session_id, bye_data, dest)
                    log("Sending BYE, closing connection", verbose)
                    break
                
                if not msg:
                    continue
                
                # Simulate loss
                if simulate_packet_loss(args.simulate_loss):
                    log(f"[DROP] Simulating packet loss for message", verbose, "SIMULATE")
                    print("[Packet dropped by simulation]")
                    continue
                
                # Create and possibly corrupt message
                app_data = create_data_message(msg)
                
                if args.simulate_corruption > 0:
                    original = app_data
                    app_data = simulate_corruption(app_data, args.simulate_corruption)
                    if app_data != original:
                        log(f"[CORRUPT] Message corrupted by simulation", verbose, "SIMULATE")
                
                log(f"Sending packet: data=\"{msg[:20]}...\"", verbose)
                
                success = tp_send(session_id, app_data, dest)
                stats["packets_sent"] += 1
                
                if success:
                    print(f"[{mode_display}] [Sent]")
                    stats["packets_received"] += 1
                else:
                    print(f"[{mode_display}] [Error: Send failed]")
                    stats["timeouts"] += 1
    
    except KeyboardInterrupt:
        print("\nInterrupted...")
    
    finally:
        stats["end_time"] = time.time()
        
        # ONCE istatistikleri al, SONRA kapat (session silinmeden once)
        if args.stats:
            print_stats(session_id)
        
        tp_close(session_id)
        print("Done.")

if __name__ == "__main__":
    main()

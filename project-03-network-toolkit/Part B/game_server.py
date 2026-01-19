#TOFIG VALIYEV 2020555303
# Proje 03 Part B - Multiplayer Tic-Tac-Toe Server
# Protokol: JSON mesajlari, \\n ile ayrilmis. (TCP Stream)
# Versiyon: 1.1

import socket
import threading
import json
import argparse
import time
import datetime

# Varsayilan Ayarlar
DEFAULT_HOST = '0.0.0.0'
DEFAULT_PORT = 12345
PROTOCOL_VERSION = 1.0

# Oyun Durumlari
WAITING = 0
PLAYING = 1
GAME_OVER = 2

class GameClientHandler:
    """
    Baglanan her oyuncuyu temsil eder ve onunla iletisimi yonetir.
    """
    def __init__(self, sock, addr, server):
        self.sock = sock
        self.addr = addr
        self.server = server
        self.nickname = f"Player-{addr[1]}" # Gecici isim
        self.room = None
        self.symbol = None # 'X' veya 'O'
        self.buffer = "" # Sticky packet cozum tamponu
        self.rematch_requested = False 
        
    def send_json(self, data):
        """
        Istemciye JSON mesaji gonderir. 
        """
        try:
            data['ver'] = PROTOCOL_VERSION
            msg_str = json.dumps(data) + "\n"
            self.sock.sendall(msg_str.encode('utf-8'))
            self.server.log(f"SENT to {self.nickname}: {msg_str.strip()}")
        except Exception as e:
            self.server.log(f"Send Error to {self.nickname}: {e}")

    def handle(self):
        """
        Istemciden gelen verileri dinler (Receiver Loop).
        """
        try:
            while True:
                data = self.sock.recv(1024)
                if not data:
                    break
                
                self.buffer += data.decode('utf-8')
                
                while "\n" in self.buffer:
                    message_str, self.buffer = self.buffer.split("\n", 1)
                    if message_str.strip():
                        self.process_message(message_str)
                        
        except Exception as e:
            self.server.log(f"Connection Error with {self.nickname}: {e}")
        finally:
            self.server.remove_client(self)
            self.sock.close()

    def process_message(self, message_str):
        self.server.log(f"RECV from {self.nickname}: {message_str}")
        try:
            msg = json.loads(message_str)
            msg_type = msg.get('type')

            if msg_type == 'HELLO':
                self.nickname = msg.get('name', self.nickname)
                self.send_json({
                    "type": "WELCOME",
                    "msg": f"Hosgeldin {self.nickname}",
                    "id": self.addr[1]
                })

            elif msg_type == 'JOIN':
                self.server.matchmake(self)

            elif msg_type == 'MOVE':
                if self.room:
                    self.room.handle_move(self, msg.get('row'), msg.get('col'))
                else:
                    self.send_error("GAME_NOT_STARTED", "Henuz bir oyunda degilsiniz.")
            
            elif msg_type == 'REMATCH':
                if self.room:
                    self.room.request_rematch(self)
            
            elif msg_type == 'EXIT' or msg_type == 'QUIT':
                self.server.log(f"{self.nickname} ayrilmak istiyor.")
                if self.room:
                    self.room.player_left(self)

        except json.JSONDecodeError:
            self.server.log(f"JSON Error from {self.nickname}")
        except Exception as e:
            self.server.log(f"Processing Error: {e}")

    def send_error(self, code, reason):
        self.send_json({"type": "ERROR", "code": code, "msg": reason})


class GameRoom:
    def __init__(self, p1, p2, server):
        self.p1 = p1
        self.p2 = p2
        self.server = server
        self.board = [None] * 9 
        self.turn = 'X' 
        self.state = PLAYING
        
        p1.room = self
        p2.room = self
        p1.symbol = 'X'
        p2.symbol = 'O'
        
        self.server.log(f"Yeni Oyun Basladi: {p1.nickname} (X) vs {p2.nickname} (O)")
        
        p1.send_json({"type": "START", "symbol": "X", "opponent": p2.nickname})
        p2.send_json({"type": "START", "symbol": "O", "opponent": p1.nickname})
        
        self.broadcast_state()

    def broadcast_state(self):
        msg = {
            "type": "UPDATE",
            "board": self.board,
            "next_turn": self.turn
        }
        self.p1.send_json(msg)
        self.p2.send_json(msg)

    def handle_move(self, player, row, col):
        if self.state != PLAYING:
            player.send_error("GAME_OVER", "Oyun zaten bitti.")
            return

        if player.symbol != self.turn:
            player.send_error("NOT_YOUR_TURN", "Sira sizde degil!")
            return

        try:
            index = int(row) * 3 + int(col)
        except:
            return

        if index < 0 or index > 8 or self.board[index] is not None:
            player.send_error("ILLEGAL_MOVE", "Gecersiz hamle.")
            return

        self.board[index] = player.symbol
        self.server.log(f"Move: {player.nickname} -> {index}")
        
        winner = self.check_winner()
        if winner:
            self.state = GAME_OVER
            self.broadcast_state()
            self.broadcast_result(winner)
        elif None not in self.board:
            self.state = GAME_OVER
            self.broadcast_state()
            self.broadcast_result("DRAW")
        else:
            self.turn = 'O' if self.turn == 'X' else 'X'
            self.broadcast_state()

    def broadcast_result(self, winner):
        msg = {"type": "RESULT", "winner": winner}
        self.p1.send_json(msg)
        self.p2.send_json(msg)

    def request_rematch(self, requestor):
        if self.state != GAME_OVER:
            requestor.send_error("GAME_NOT_OVER", "Oyun bitmeden rematch istenemez.")
            return

        other = self.p2 if requestor == self.p1 else self.p1
        
        if getattr(other, 'rematch_requested', False):
            self.restart_game()
        else:
            requestor.rematch_requested = True
            requestor.send_json({"type": "INFO", "msg": "Rematch istegi gonderildi, rakip bekleniyor..."})
            other.send_json({"type": "REMATCH_REQUEST", "msg": "Rakip tekrar oynamak istiyor!"})

    def restart_game(self):
        self.board = [None] * 9
        self.state = PLAYING
        self.turn = 'X' 
        
        self.p1.rematch_requested = False
        self.p2.rematch_requested = False
        
        # Sembolleri degis
        self.p1.symbol, self.p2.symbol = self.p2.symbol, self.p1.symbol
        
        self.server.log(f"Rematch Basladi: {self.p1.nickname} ({self.p1.symbol}) vs {self.p2.nickname} ({self.p2.symbol})")
        
        self.p1.send_json({"type": "START", "symbol": self.p1.symbol, "opponent": self.p2.nickname})
        self.p2.send_json({"type": "START", "symbol": self.p2.symbol, "opponent": self.p1.nickname})
        self.broadcast_state()

    def player_left(self, player):
        other = self.p2 if player == self.p1 else self.p1
        if self.state != GAME_OVER:
             other.send_json({"type": "OPPONENT_LEFT", "msg": "Rakip oyundan ayrildi. Kazandin!"})
        else:
             other.send_json({"type": "OPPONENT_LEFT", "msg": "Rakip odadan ayrildi."})
        self.state = GAME_OVER
        self.server.close_room(self)

    def check_winner(self):
        wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
        for a, b, c in wins:
            if self.board[a] and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        return None

class GameServer:
    def __init__(self, host, port):
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((host, port))
        
        self.clients = []
        self.queue = []
        self.rooms = []
        self.port = port
        self.log_lock = threading.Lock()

    def log(self, message):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.log_lock:
            try:
                print(f"[{timestamp}] {message}")
            except:
                pass

    def start(self):
        self.server_sock.listen(5)
        
        # IP Bulma ve Gosterme
        try:
            s_ip = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s_ip.connect(('8.8.8.8', 1))
            local_ip = s_ip.getsockname()[0]
            s_ip.close()
        except:
            local_ip = "127.0.0.1"

        self.log(f"Sunucu {self.port} portunda baslatildi.")
        self.log(f"YEREL AG IP ADRESINIZ: {local_ip}")
        self.log(f"Diger cihazlardan baglanmak icin bu IP'yi kullanin.")

        while True:
            client_sock, addr = self.server_sock.accept()
            self.log(f"Yeni baglanti: {addr}")
            
            handler = GameClientHandler(client_sock, addr, self)
            self.clients.append(handler)
            
            t = threading.Thread(target=handler.handle)
            t.daemon = True
            t.start()
            
    def remove_client(self, client):
        if client in self.clients:
            self.clients.remove(client)
        if client in self.queue:
            self.queue.remove(client)
        self.log(f"Baglanti koptu: {client.nickname}")

    def matchmake(self, client):
        if client in self.queue:
            return 

        if len(self.queue) > 0:
            opponent = self.queue.pop(0)
            if opponent == client:
                self.queue.append(client)
                return
            new_room = GameRoom(opponent, client, self)
            self.rooms.append(new_room)
        else:
            self.queue.append(client)
            client.send_json({"type": "INFO", "msg": "Rakip bekleniyor..."})
            self.log(f"{client.nickname} kuyruğa eklendi.")

    def close_room(self, room):
        if room in self.rooms:
            self.rooms.remove(room)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multiplayer Tic-Tac-Toe Sunucusu")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Sunucu port numarasi")
    parser.add_argument("--host", type=str, default=DEFAULT_HOST, help="Dinlenecek IP")
    
    args = parser.parse_args()
    
    server = GameServer(args.host, args.port)
    server.start()

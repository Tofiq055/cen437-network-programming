#!/usr/bin/env python3
# Proje 02 - Sohbet Sunucusu
# Bu kod week03 ve week05'teki orneklerden yararlanilarak yazilmistir. TOFIG VALIYEV 2020555303

import select
import socket
import sys
import signal
import pickle
import struct
import argparse
import threading
import time
import datetime
import os
from collections import deque

# Websocket kutuphanesi var mi diye kontrol ediyoruz
# Eger yoksa hata vermesin diye try-except kullandim
try:
    import asyncio
    import websockets
    import http.server
    import socketserver
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    print("Uyari: 'websockets' kutuphanesi bulunamadi. Web ozellikleri calismayabilir.")
    WEBSOCKETS_AVAILABLE = False

# Degiskenler
connected_clients = {} # Bagli kullanicilari tutan sozluk
message_log = [] # Web sayfasinda gostermek icin mesajlari burada tutuyoruz
total_messages = 0
server_running = True

# Ayarlar
MAX_MSG_RATE = 5 # Saniyede en fazla kac mesaj atilabilir
RATE_TIME_WINDOW = 2.0 # Sure siniri (saniye)
LOG_FILE = "chat_log.txt"

# --- Yardimci Fonksiyonlar ---
def send_data(channel, *args):
    # Veriyi paketleyip gondermek icin bu fonksiyonu kullaniyoruz
    try:
        buffer = pickle.dumps(args)
        value = socket.htonl(len(buffer))
        size = struct.pack("L", value)
        channel.send(size)
        channel.send(buffer)
    except Exception as e:
        print(f"Gonderme hatasi: {e}")

def receive_data(channel):
    # Gelen veriyi almak icin
    try:
        size_data = channel.recv(struct.calcsize("L"))
        if not size_data:
            return ''
        size = socket.ntohl(struct.unpack("L", size_data)[0])
        buf = b""
        while len(buf) < size:
            chunk = channel.recv(size - len(buf))
            if not chunk:
                break
            buf += chunk
        return pickle.loads(buf)[0]
    except struct.error:
        return ''
    except Exception as e:
        print(f"Alma hatasi: {e}")
        return ''

def log_event(message):
    # Mesajlari hem ekrana hem dosyaya yazdiriyoruz
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_msg = f"[{timestamp}] {message}"
    print(formatted_msg)
    
    # Dosyaya kaydetme kismi
    with open(LOG_FILE, "a") as f:
        f.write(formatted_msg + "\n")
    
    # Web arayuzu icin listeye ekliyoruz
    message_log.append(formatted_msg)
    # Cok fazla yer kaplamasin diye son 100 mesaji tutuyoruz sadece
    if len(message_log) > 100:
        message_log.pop(0)

# --- Web ve WebSocket Sunucusu ---
if WEBSOCKETS_AVAILABLE:
    ws_connected = set()

    # Loglari gosteren basit bir HTTP sunucusu
    class LogRequestHandler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/':
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                # Basit bir HTML sayfasi olusturuyoruz
                html = """
                <html>
                <head><title>Sohbet Loglari</title></head>
                <body>
                    <h1>Canli Sohbet Loglari</h1>
                    <div id="logs" style="border:1px solid #ccc; height:400px; overflow:auto; padding:10px;"></div>
                    <script>
                        var ws = new WebSocket("ws://" + window.location.hostname + ":8765");
                        ws.onmessage = function(event) {
                            var logs = document.getElementById("logs");
                            var msg = document.createElement("div");
                            msg.textContent = event.data;
                            logs.appendChild(msg);
                            logs.scrollTop = logs.scrollHeight;
                        };
                    </script>
                </body>
                </html>
                """
                self.wfile.write(html.encode())
            else:
                super().do_GET()

    async def ws_handler(websocket):
        ws_connected.add(websocket)
        try:
            # Onceki mesajlari yeni gelene gonderelim
            for msg in message_log:
                await websocket.send(msg)
            
            # Baglantiyi acik tut
            await asyncio.Future() 
        except:
            pass
        finally:
            ws_connected.remove(websocket)

    async def broadcast_ws_logs():
        # Surekli yeni log var mi diye kontrol edip web sayfasina gonderiyor
        last_index = 0
        while True:
            if len(message_log) > last_index:
                new_msgs = message_log[last_index:]
                last_index = len(message_log)
                if ws_connected:
                    tasks = [asyncio.create_task(ws.send(msg)) for ws in ws_connected for msg in new_msgs]
                    if tasks:
                        await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.sleep(0.5)

    async def start_ws_server(ws_port):
        server = await websockets.serve(lambda ws: ws_handler(ws), "0.0.0.0", ws_port)
        print(f"WebSocket sunucusu port {ws_port} uzerinde calisiyor")
        await asyncio.gather(server.wait_closed(), broadcast_ws_logs())

    def run_web_servers(http_port, ws_port):
        # HTTP sunucusunu baslat
        httpd = socketserver.TCPServer(("", http_port), LogRequestHandler)
        print(f"HTTP sunucusu port {http_port} uzerinde calisiyor")
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        
        # WebSocket sunucusunu baslat
        asyncio.run(start_ws_server(ws_port))

# --- Ana Sohbet Sunucusu Sinifi ---
class ChatServer:
    def __init__(self, port, backlog=5):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(('0.0.0.0', port))
        self.server.listen(backlog)
        self.outputs = []
        self.inputs = [self.server]
        print(f"Sohbet Sunucusu port {port} uzerinde dinleniyor...")

    def get_unique_nickname(self, name):
        # Ayni isimde baskasi var mi kontrol et
        existing_names = [info['name'] for info in connected_clients.values()]
        if name not in existing_names:
            return name
        # Varsa sonuna rastgele sayi ekle
        import random
        while True:
            new_name = f"{name}{random.randint(100, 999)}"
            if new_name not in existing_names:
                return new_name

    def handle_private_message(self, sender_sock, target_name, message):
        sender_name = connected_clients[sender_sock]['name']
        target_sock = None
        # Hedef kisiyi bulmaya calisiyoruz
        for sock, info in connected_clients.items():
            if info['name'] == target_name:
                target_sock = sock
                break
        
        if target_sock:
            timestamp = datetime.datetime.now().strftime("%H:%M:%S")
            # Hedefe gonder
            msg_to_target = f"\n[Ozel Mesaj {sender_name} -> {timestamp}]: {message}"
            send_data(target_sock, msg_to_target)
            # Gonderene de bilgi ver
            msg_to_sender = f"\n[Ozel Mesaj -> {target_name} {timestamp}]: {message}"
            send_data(sender_sock, msg_to_sender)
            log_event(f"Ozel Mesaj: {sender_name} -> {target_name}: {message}")
        else:
            send_data(sender_sock, f"\nSunucu: '{target_name}' adli kullanici bulunamadi.")

    def run(self):
        global total_messages
        while server_running:
            try:
                readable, writeable, exceptional = select.select(self.inputs, self.outputs, [])
            except select.error:
                break

            for sock in readable:
                if sock == self.server:
                    # Yeni baglanti geldi
                    client, address = self.server.accept()
                    try:
                        # Isim istiyoruz: "NAME: <isim>"
                        raw_name = receive_data(client)
                        if raw_name.startswith('NAME: '):
                            requested_name = raw_name.split('NAME: ')[1]
                            
                            # Isim cakismasi varsa duzelt
                            final_name = self.get_unique_nickname(requested_name)
                            
                            connected_clients[client] = {
                                'name': final_name,
                                'addr': address,
                                'last_msg_time': 0,
                                'msg_count': 0
                            }
                            self.inputs.append(client)
                            self.outputs.append(client)
                            
                            # Kullaniciya ismini bildir
                            send_data(client, 'CLIENT: ' + str(address[0]))
                            send_data(client, f"Hosgeldin! Su anki ismin: {final_name}")
                            
                            log_event(f"Yeni baglanti: {final_name} ({address})")
                            
                            # Digerlerine haber ver
                            join_msg = f"\nSunucu: {final_name} sohbete katildi."
                            for out in self.outputs:
                                if out != client:
                                    send_data(out, join_msg)
                        else:
                            client.close()
                    except Exception as e:
                        print(f"Baglanti hatasi: {e}")
                        client.close()
                else:
                    # Mesaj geldi
                    try:
                        data = receive_data(sock)
                        if data:
                            sender_info = connected_clients[sock]
                            sender_name = sender_info['name']
                            
                            # Spam kontrolu (Rate Limiting)
                            current_time = time.time()
                            if current_time - sender_info['last_msg_time'] < RATE_TIME_WINDOW:
                                sender_info['msg_count'] += 1
                            else:
                                sender_info['msg_count'] = 1
                                sender_info['last_msg_time'] = current_time
                            
                            if sender_info['msg_count'] > MAX_MSG_RATE:
                                send_data(sock, "\nSunucu: Cok hizli mesaj atiyorsun. Biraz yavasla!")
                                continue

                            # Komut kontrolu
                            if data.startswith('!private '):
                                # Kullanim: !private <kisi> <mesaj>
                                parts = data.split(' ', 2)
                                if len(parts) >= 3:
                                    target = parts[1]
                                    msg = parts[2]
                                    self.handle_private_message(sock, target, msg)
                                else:
                                    send_data(sock, "\nKullanim: !private <kullanici_adi> <mesaj>")
                            elif data.strip() == '!exit':
                                # Cikis istegi
                                raise socket.error("Cikis istendi")
                            elif data.strip() == '!list':
                                user_list = ", ".join([i['name'] for i in connected_clients.values()])
                                send_data(sock, f"\nBagli kullanicilar: {user_list}")
                            else:
                                # Herkese gonder (Broadcast)
                                timestamp = datetime.datetime.now().strftime("%H:%M:%S")
                                public_msg = f"\n[{timestamp}] {sender_name}: {data}"
                                total_messages += 1
                                log_event(f"Genel: {sender_name}: {data}")
                                
                                for out in self.outputs:
                                    send_data(out, public_msg)
                        else:
                            # Bos veri geldiyse kopmus demektir
                            raise socket.error("Bos veri")
                    except Exception as e:
                        # Baglanti koptu
                        if sock in connected_clients:
                            name = connected_clients[sock]['name']
                            log_event(f"Kullanici ayrildi: {name}")
                            del connected_clients[sock]
                            leave_msg = f"\nSunucu: {name} sohbetten ayrildi."
                            for out in self.outputs:
                                if out != sock:
                                    send_data(out, leave_msg)
                        
                        if sock in self.inputs:
                            self.inputs.remove(sock)
                        if sock in self.outputs:
                            self.outputs.remove(sock)
                        sock.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Proje 02 Sohbet Sunucusu')
    parser.add_argument('--port', type=int, default=5000, help='Sohbet Portu')
    parser.add_argument('--http_port', type=int, default=8000, help='HTTP Portu')
    parser.add_argument('--ws_port', type=int, default=8765, help='WebSocket Portu')
    args = parser.parse_args()

    # Web sunucusunu arka planda baslat
    if WEBSOCKETS_AVAILABLE:
        t = threading.Thread(target=run_web_servers, args=(args.http_port, args.ws_port), daemon=True)
        t.start()
    else:
        print("Web ozellikleri kapali cunku gerekli kutuphaneler yok.")

    # Durum izleme (Monitor)
    def monitor_loop():
        while True:
            time.sleep(10) # Her 10 saniyede bir
            count = len(connected_clients)
            print(f"\n[DURUM] Bagli Kisi Sayisi: {count} | Toplam Mesaj: {total_messages}")

    t_monitor = threading.Thread(target=monitor_loop, daemon=True)
    t_monitor.start()

    # Sunucuyu baslat
    server = ChatServer(args.port)
    try:
        server.run()
    except KeyboardInterrupt:
        print("Sunucu kapatiliyor...")

#!/usr/bin/env python3
# Proje 02 - Sohbet Relay (Araci)
# Bu kod week03'teki proxy orneginden yararlanilarak yazilmistir. TOFIG VALIYEV 2020555303

import socket
import threading
import pickle
import struct
import argparse
import select

# --- Yardimci Fonksiyonlar (Diger dosyalarla ayni) ---
def send_data(channel, *args):
    try:
        buffer = pickle.dumps(args)
        value = socket.htonl(len(buffer))
        size = struct.pack("L", value)
        channel.send(size)
        channel.send(buffer)
    except:
        pass

def receive_data(channel):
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
    except:
        return ''

def handle_client(client_sock, server_host, server_port):
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        server_sock.connect((server_host, server_port))
    except Exception as e:
        print(f"Sunucuya baglanilamadi: {e}")
        client_sock.close()
        return

    # --- Baglanti Yakalama (Handshake Interception) ---
    try:
        # 1. Istemciden NAME verisini al
        # receive_data kullanamiyoruz cunku veriyi degistirmemiz lazim
        # ve orjinal veriyi bozmadan okumamiz gerekiyor.
        
        # Once boyutu oku
        size_data = client_sock.recv(struct.calcsize("L"))
        if not size_data:
            client_sock.close()
            server_sock.close()
            return
            
        size = socket.ntohl(struct.unpack("L", size_data)[0])
        buf = b""
        while len(buf) < size:
            chunk = client_sock.recv(size - len(buf))
            if not chunk:
                break
            buf += chunk
            
        data = pickle.loads(buf)[0] # Bu "NAME: <isim>" olmali
        
        if data.startswith('NAME: '):
            original_name = data.split('NAME: ')[1]
            new_name = f"*{original_name}"
            print(f"Relay baglantisi: {original_name} -> {new_name}")
            
            # Degistirilmis ismi sunucuya gonder
            send_data(server_sock, f"NAME: {new_name}")
        else:
            # Eger NAME degilse oldugu gibi gonder (normalde olmaz)
            send_data(server_sock, data)

    except Exception as e:
        print(f"Baglanti hatasi: {e}")
        client_sock.close()
        server_sock.close()
        return

    # --- Veri Aktarim Dongusu ---
    # Select kullanarak iki taraf arasinda veri tasiyoruz
    inputs = [client_sock, server_sock]
    running = True
    while running:
        try:
            readable, _, _ = select.select(inputs, [], [])
            for s in readable:
                if s == client_sock:
                    data = s.recv(4096)
                    if not data:
                        running = False
                        break
                    server_sock.sendall(data)
                elif s == server_sock:
                    data = s.recv(4096)
                    if not data:
                        running = False
                        break
                    client_sock.sendall(data)
        except:
            break
            
    client_sock.close()
    server_sock.close()
    print("Relay baglantisi kapandi.")

def start_relay(local_port, server_host, server_port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('0.0.0.0', local_port))
    server.listen(5)
    print(f"Relay port {local_port} uzerinde calisiyor, hedef: {server_host}:{server_port}")
    
    while True:
        client_sock, addr = server.accept()
        print(f"Baglanti kabul edildi: {addr}")
        t = threading.Thread(target=handle_client, args=(client_sock, server_host, server_port), daemon=True)
        t.start()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Sohbet Relay (Araci)')
    parser.add_argument('--port', type=int, default=5001, help='Relay Portu')
    parser.add_argument('--server_host', default='localhost', help='Ana Sunucu Adresi')
    parser.add_argument('--server_port', type=int, default=5000, help='Ana Sunucu Portu')
    args = parser.parse_args()

    start_relay(args.port, args.server_host, args.server_port)

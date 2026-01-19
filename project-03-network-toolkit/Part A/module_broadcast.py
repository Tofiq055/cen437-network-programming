#!/usr/bin/env python3
# Modul F: Broadcast Mesajlasma (Yayin) TOFIG VALIYEV - 2020555303
# Kaynak: hafta05/08a-bc-sender.py ve 08b-bc-receiver.py

import socket
import threading
import time

BROADCAST_PORT = 6000
BUFFER_SIZE = 1024

class BroadcastListener(threading.Thread):
    def __init__(self, callback=None):
        super().__init__()
        self.callback = callback
        self.running = True
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Broadcast dinlemek icin
        self.sock.bind(('', BROADCAST_PORT))
        self.daemon = True # Ana program kapaninca bu da kapansin
        
    def run(self):
        print(f"Broadcast Dinleyici {BROADCAST_PORT} portunda arka planda calisiyor...")
        while self.running:
            try:
                message, addr = self.sock.recvfrom(BUFFER_SIZE)
                decoded_msg = message.decode('utf-8')
                
                log_msg = f"[Broadcast] {addr[0]}: {decoded_msg}"
                print(f"\n{log_msg}") # Konsola da yaz
                
                # GUI varsa oraya ilet
                if self.callback:
                    self.callback(decoded_msg, addr[0])
                    
            except Exception as e:
                # Kapanirken hata olabilir, onemli degil
                if self.running:
                    print(f"Dinleme Hatasi: {e}")

    def stop(self):
        self.running = False
        self.sock.close()

def send_broadcast(message):
    """
    Agdaki herkese mesaj gonderir.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        # 255.255.255.255 tum aga gonderir
        s.sendto(message.encode('utf-8'), ('<broadcast>', BROADCAST_PORT))
        print(f"Broadcast Gonderildi: {message}")
        s.close()
    except Exception as e:
        print(f"Gonderme Hatasi: {e}")

if __name__ == "__main__":
    # Test icin basit dinleyici ve gonderici
    listener = BroadcastListener()
    listener.start()
    
    time.sleep(1) # Dinleyici baslasin
    
    while True:
        msg = input("Gonderilecek Mesaj (Cikis icin q): ")
        if msg == 'q':
            listener.stop()
            break
        send_broadcast(msg)

#!/usr/bin/env python3
# Proje 02 - Sohbet Istemcisi (Client)
# Bu kod week03'teki ornekten yararlanilarak yazilmistir. TOFIG VALIYEV 2020555303

import socket
import sys
import pickle
import struct
import argparse
import threading

# --- Yardimci Fonksiyonlar (Sunucu ile ayni) ---
def send_data(channel, *args):
    try:
        buffer = pickle.dumps(args)
        value = socket.htonl(len(buffer))
        size = struct.pack("L", value)
        channel.send(size)
        channel.send(buffer)
    except Exception as e:
        print(f"Gonderme hatasi: {e}")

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
    except struct.error:
        return ''
    except Exception as e:
        print(f"Alma hatasi: {e}")
        return ''

class ChatClient:
    """Konsol Sohbet Istemcisi"""
    def __init__(self, name, host, port):
        self.name = name
        self.host = host
        self.port = port
        self.sock = None
        self.connected = False
        self.prompt = f"[{name}]> "

    def connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            print(f"Sunucuya baglanildi: {self.host}:{self.port}")
            
            # Ismimizi gonderiyoruz
            send_data(self.sock, f'NAME: {self.name}')
            
            # Sunucudan cevap bekliyoruz ama thread baslatacagimiz icin
            # burada beklememize gerek yok, mesajlar akmaya baslayacak.
            self.connected = True
            
            # Yardim menusu
            print("-" * 50)
            print("Sohbete Hosgeldiniz!")
            print("Komutlar:")
            print("  !list              - Bagli kisileri goster")
            print("  !private <kisi> <mesaj> - Ozel mesaj gonder")
            print("  !exit              - Cikis yap")
            print("-" * 50)
            
        except Exception as e:
            print(f"Baglanti basarisiz: {e}")
            sys.exit(1)

    def input_loop(self):
        """Kullanicidan girdi alan thread"""
        while self.connected:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                line = line.strip()
                if line:
                    send_data(self.sock, line)
                    if line == '!exit':
                        self.connected = False
                        self.sock.close()
                        print("Cikiliyor...")
                        sys.exit(0)
            except:
                break

    def run(self):
        self.connect()
        
        # Girdi alma threadini baslat
        t = threading.Thread(target=self.input_loop, daemon=True)
        t.start()
        
        # Mesaj alma dongusu (Ana thread)
        while self.connected:
            try:
                data = receive_data(self.sock)
                if not data:
                    print("\nSunucu ile baglanti koptu.")
                    self.connected = False
                    break
                
                # Ozel mesajlari kontrol et (CLIENT: IP gibi)
                if data.startswith('CLIENT: '):
                    # Bunu gormezden geliyoruz, arka planda lazim olabilir
                    pass
                else:
                    print(f"\n{data}")
                    sys.stdout.write(self.prompt)
                    sys.stdout.flush()
            except socket.error:
                print("\nSoket hatasi.")
#!/usr/bin/env python3
# Proje 02 - Sohbet İstemcisi (Client)
# Bu kod week03'teki örnekten yararlanılarak yazılmıştır.

import socket
import sys
import pickle
import struct
import argparse
import threading

# --- Yardımcı Fonksiyonlar (Sunucu ile aynı) ---
def send_data(channel, *args):
    try:
        buffer = pickle.dumps(args)
        value = socket.htonl(len(buffer))
        size = struct.pack("L", value)
        channel.send(size)
        channel.send(buffer)
    except Exception as e:
        print(f"Gonderme hatasi: {e}")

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
    except struct.error:
        return ''
    except Exception as e:
        print(f"Alma hatasi: {e}")
        return ''

class ChatClient:
    """Konsol Sohbet Istemcisi"""
    def __init__(self, name, host, port):
        self.name = name
        self.host = host
        self.port = port
        self.sock = None
        self.connected = False
        self.prompt = f"[{name}]> "

    def connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            print(f"Sunucuya baglanildi: {self.host}:{self.port}")
            
            # İsmimizi gönderiyoruz
            send_data(self.sock, f'NAME: {self.name}')
            
            # Sunucudan cevap bekliyoruz ama thread başlatacağımız için
            # burada beklememize gerek yok, mesajlar akmaya başlayacak.
            self.connected = True
            
            # Yardım menüsü
            print("-" * 50)
            print("Sohbete Hosgeldiniz!")
            print("Komutlar:")
            print("  !list              - Bagli kisileri goster")
            print("  !private <kisi> <mesaj> - Ozel mesaj gonder")
            print("  !exit              - Cikis yap")
            print("-" * 50)
            
        except Exception as e:
            print(f"Baglanti basarisiz: {e}")
            sys.exit(1)

    def input_loop(self):
        """Kullanicidan girdi alan thread"""
        while self.connected:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                line = line.strip()
                if line:
                    send_data(self.sock, line)
                    if line == '!exit':
                        self.connected = False
                        self.sock.close()
                        print("Cikiliyor...")
                        sys.exit(0)
            except:
                break

    def run(self):
        self.connect()
        
        # Girdi alma thread'ini başlat
        t = threading.Thread(target=self.input_loop, daemon=True)
        t.start()
        
        # Mesaj alma döngüsü (Ana thread)
        while self.connected:
            try:
                data = receive_data(self.sock)
                if not data:
                    print("\nSunucu ile baglanti koptu.")
                    self.connected = False
                    break
                
                # Özel mesajları kontrol et (CLIENT: IP gibi)
                if data.startswith('CLIENT: '):
                    # Bunu görmezden geliyoruz, arka planda lazım olabilir
                    pass
                else:
                    print(f"\n{data}")
                    sys.stdout.write(self.prompt)
                    sys.stdout.flush()
            except socket.error:
                print("\nSoket hatasi.")
                break
            except Exception as e:
                print(f"\nHata: {e}")
                break

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Sohbet Istemcisi')
    parser.add_argument('--name', required=True, help='Kullanici adiniz')
    parser.add_argument('--host', default='localhost', help='Sunucu adresi')
    parser.add_argument('--port', type=int, default=5000, help='Sunucu portu')
    args = parser.parse_args()

    # İsim kontrolü: * ile başlayamaz
    if args.name.startswith('*'):
        print("Hata: Kullanici adi '*' ile baslayamaz! Bu karakter ozel amacla kullaniliyor.")
        sys.exit(1)

    client = ChatClient(args.name, args.host, args.port)
    client.run()

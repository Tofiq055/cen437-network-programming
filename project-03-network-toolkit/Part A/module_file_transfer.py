#!/usr/bin/env python3
# Modul C: Dosya Transferi (File Transfer) TOFIG VALIYEV - 2020555303
# Kaynak: hafta05/01-ftp-server.py ve 02-ftp-client.py mantigi

import socket
import os
import json

# Sabitler
SERVER_HOST = '0.0.0.0'
SERVER_PORT = 5002
BUFFER_SIZE = 4096
SHARED_FOLDER = "shared_files"
DOWNLOAD_FOLDER = "downloads"

# Klasorler yoksa olustur
if not os.path.exists(SHARED_FOLDER):
    os.makedirs(SHARED_FOLDER)
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

class FileServer:
    def __init__(self, port=SERVER_PORT):
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind((SERVER_HOST, self.port))
        self.sock.listen(5)
        
        # IP'yi bul
        try:
            s_ip = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s_ip.connect(('8.8.8.8', 1))
            local_ip = s_ip.getsockname()[0]
            s_ip.close()
        except:
            local_ip = "127.0.0.1"

        print(f"Dosya Sunucusu {self.port} portunda baslatildi...")
        print(f"Bu cihazin IP Adresi: {local_ip} (Istemcide bu adresi kullanin!)")
        print(f"Paylasilan Klasor: {os.path.abspath(SHARED_FOLDER)}")

    def start(self):
        while True:
            client_sock, addr = self.sock.accept()
            print(f"Baglanti: {addr}")
            self.handle_client(client_sock)

    def handle_client(self, client_sock):
        try:
            # 1. Dosya listesini gonder
            files = os.listdir(SHARED_FOLDER)
            # Sadece dosyalari al
            files = [f for f in files if os.path.isfile(os.path.join(SHARED_FOLDER, f))]
            
            # JSON formatinda gonder
            files_json = json.dumps(files)
            client_sock.send(files_json.encode())
            
            # 2. Istemciden dosya istegi bekle
            filename = client_sock.recv(1024).decode()
            if not filename:
                return

            filepath = os.path.join(SHARED_FOLDER, filename)
            
            if os.path.exists(filepath) and os.path.isfile(filepath):
                # Dosya boyutunu gonder
                filesize = os.path.getsize(filepath)
                client_sock.send(f"FOUND {filesize}".encode())
                
                # Istemci hazir mi?
                ack = client_sock.recv(1024) # Bekle
                
                # Dosyayi gonder
                with open(filepath, "rb") as f:
                    while True:
                        bytes_read = f.read(BUFFER_SIZE)
                        if not bytes_read:
                            break
                        client_sock.sendall(bytes_read)
                print(f"{filename} gonderildi.")
            else:
                client_sock.send("NOT_FOUND".encode())
                
        except Exception as e:
            print(f"Hata: {e}")
        finally:
            client_sock.close()

class FileClient:
    def __init__(self, server_ip, port=SERVER_PORT):
        self.server_ip = server_ip
        self.port = port

    def start(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((self.server_ip, self.port))
            
            # 1. Dosya listesini al
            data = s.recv(4096).decode()
            files = json.loads(data)
            
            print("\n--- Sunucudaki Dosyalar ---")
            for i, f in enumerate(files):
                print(f"{i+1}. {f}")
            
            if not files:
                print("Sunucuda dosya yok.")
                return

            choice = input("\nIndirmek istediginiz dosya numarasi (Cikis icin q): ")
            if choice.lower() == 'q':
                return
                
            try:
                selected_file = files[int(choice) - 1]
            except:
                print("Gecersiz secim.")
                return
            
            # 2. Istegi gonder
            s.send(selected_file.encode())
            
            # 3. Cevabi bekle
            response = s.recv(1024).decode()
            if response.startswith("FOUND"):
                filesize = int(response.split()[1])
                print(f"Dosya bulundu! Boyut: {filesize} bytes. Indiriliyor...")
                
                s.send(b"ACK") # Gondermeye basla
                
                save_path = os.path.join(DOWNLOAD_FOLDER, selected_file)
                with open(save_path, "wb") as f:
                    received = 0
                    while received < filesize:
                        chunk = s.recv(BUFFER_SIZE)
                        if not chunk:
                            break
                        f.write(chunk)
                        received += len(chunk)
                        
                print(f"Dosya basariyla indirildi: {save_path}")
            else:
                print("Hata: Dosya sunucuda bulunamadi.")
                
            s.close()
        except Exception as e:
            print(f"Baglanti hatasi: {e}")

if __name__ == "__main__":
    mode = input("Mod (server/client): ").lower()
    if mode == 'server':
        s = FileServer()
        s.start()
    else:
        ip = input("Sunucu IP: ")
        c = FileClient(ip)
        c.start()

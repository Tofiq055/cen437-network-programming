#TOFIG VALIYEV 2020555303
# Proje 03 Part B - Multiplayer Tic-Tac-Toe Client
# Arayuz: Tkinter
# Protokol: JSONla olusturulan custom protokol (ve iletisim protokolü TCP)

import socket
import threading
import json
import tkinter as tk
from tkinter import messagebox, simpledialog
import argparse

PROTOCOL_VERSION = 1.0

class LoginDialog(tk.Toplevel):
    """
    Baglanti bilgilerini almak icin acilan pencere.
    """
    def __init__(self, parent, defaults=None):
        super().__init__(parent)
        self.title("Giris Yap")
        self.geometry("300x350")
        self.result = None
        self.defaults = defaults or {}
        
        tk.Label(self, text="Sunucu IP:").pack(pady=5)
        self.entry_ip = tk.Entry(self)
        self.entry_ip.insert(0, self.defaults.get('host', "127.0.0.1"))
        self.entry_ip.pack(pady=5)
        
        tk.Label(self, text="Port:").pack(pady=5)
        self.entry_port = tk.Entry(self)
        self.entry_port.insert(0, str(self.defaults.get('port', "12345")))
        self.entry_port.pack(pady=5)
        
        tk.Label(self, text="Isminiz:").pack(pady=5)
        self.entry_name = tk.Entry(self)
        self.entry_name.insert(0, self.defaults.get('name', "Oyuncu"))
        self.entry_name.pack(pady=5)
        
        tk.Button(self, text="Baglan", command=self.on_connect, bg="#4CAF50", fg="white").pack(pady=15)
        
        # Pencere kapatilimazsa program dursun engellemek icin
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_connect(self):
        self.result = (self.entry_ip.get(), self.entry_port.get(), self.entry_name.get())
        self.destroy()

    def on_close(self):
        self.destroy()

class TicTacToeClient:
    def __init__(self, root, args=None):
        self.root = root
        self.root.withdraw() # Ana pencereyi gizle
        
        self.symbol = None 
        self.my_turn = False
        self.board_buttons = []
        self.sock = None
        self.running = True
        self.buffer = "" 
        
        # Arayuzu hazirla (ama gizli)
        self.setup_ui()

        # Varsayilanlar
        self.defaults = {}
        if args:
            if args.host: self.defaults['host'] = args.host
            if args.port: self.defaults['port'] = args.port
            if args.name: self.defaults['name'] = args.name

        # Baglanti dongusu (Basarisiz olursa tekrar sor)
        while True:
            dialog = LoginDialog(root, defaults=self.defaults)
            root.wait_window(dialog)
            
            if not dialog.result:
                # Kullanici pencereyi kapatti, tamamen cik
                try:
                    root.destroy()
                except:
                    pass
                return
            
            self.host, port_str, self.name = dialog.result
            
            # Bir sonraki deneme icin varsayilanlari guncelle
            self.defaults['host'] = self.host
            self.defaults['port'] = port_str
            self.defaults['name'] = self.name
            
            try:
                self.port = int(port_str)
            except:
                messagebox.showerror("Hata", "Port numarasi sayi olmalidir!")
                continue

            # Baglanmayi dene
            if self.connect_to_server():
                # Basarili!
                self.root.deiconify()
                self.root.title(f"Tic-Tac-Toe - {self.name}")
                break
            else:
                # Basarisiz, dongu basa doner (LoginDialog tekrar acilir)
                pass

    def setup_ui(self):
        self.status_label = tk.Label(self.root, text="Sunucuya Baglaniliyor...", font=("Arial", 12))
        self.status_label.pack(pady=10)

        frame = tk.Frame(self.root)
        frame.pack()
        
        for i in range(9):
            btn = tk.Button(frame, text="", font=("Arial", 20, "bold"), width=5, height=2,
                            command=lambda idx=i: self.on_click(idx))
            btn.grid(row=i//3, column=i%3, padx=5, pady=5)
            self.board_buttons.append(btn)
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def connect_to_server(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5) # 5 saniye zaman asimi
            self.sock.connect((self.host, self.port))
            self.sock.settimeout(None)
            
            t = threading.Thread(target=self.receive_loop)
            t.daemon = True
            t.start()
            
            self.send_json({"type": "HELLO", "name": self.name})
            self.send_json({"type": "JOIN"})
            return True
            
        except Exception as e:
            messagebox.showerror("Baglanti Hatasi", f"Sunucuya baglanilamadi ({self.host}:{self.port}):\n{e}\n\nLutfen IP ve Portu kontrol edip tekrar deneyin.")
            return False

    def send_json(self, data):
        if not self.sock:
            return
        try:
            data['ver'] = PROTOCOL_VERSION
            msg_str = json.dumps(data) + "\n"
            self.sock.sendall(msg_str.encode('utf-8'))
        except Exception as e:
            print(f"Gonderme Hatasi: {e}")

    def on_click(self, index):
        if not self.my_turn:
            messagebox.showwarning("Uyari", "Sira sizde degil!")
            return
        
        if self.board_buttons[index]['text'] != "":
            return

        row = index // 3
        col = index % 3
        self.send_json({"type": "MOVE", "row": row, "col": col})

    def receive_loop(self):
        while self.running:
            try:
                data = self.sock.recv(1024)
                if not data:
                    break
                
                self.buffer += data.decode('utf-8')
                
                while "\n" in self.buffer:
                    msg_str, self.buffer = self.buffer.split("\n", 1)
                    if msg_str.strip():
                        self.root.after(0, lambda m=msg_str: self.process_message(m))
                        
            except Exception as e:
                print(f"Baglanti Hatasi: {e}")
                break
        
        if self.running: 
             self.root.after(0, lambda: messagebox.showerror("Hata", "Baglanti kesildi."))
             self.root.after(0, self.root.destroy)

    def process_message(self, msg_str):
        try:
            msg = json.loads(msg_str)
            msg_type = msg.get('type')
            
            if msg_type == 'WELCOME':
                self.status_label.config(text="Oda Bekleniyor...")
                
            elif msg_type == 'INFO':
                info = msg.get('msg')
                self.status_label.config(text=info)

            elif msg_type == 'START':
                self.symbol = msg.get('symbol')
                opp = msg.get('opponent')
                self.status_label.config(text=f"Oyun Basladi! Sen: {self.symbol} vs {opp}")
                self.root.title(f"Tic-Tac-Toe ({self.symbol}) - {self.name} vs {opp}")
                
                for btn in self.board_buttons:
                    btn.config(text="", fg="black", bg="SystemButtonFace")

            elif msg_type == 'UPDATE':
                board = msg.get('board')
                next_turn = msg.get('next_turn')
                self.my_turn = (next_turn == self.symbol)
                self.update_board_ui(board, next_turn)

            elif msg_type == 'RESULT':
                winner = msg.get('winner')
                if winner == self.symbol:
                    txt = "KAZANDIN!"
                    color = "green"
                elif winner == "DRAW":
                    txt = "BERABERE!"
                    color = "orange"
                else:
                    txt = "KAYBETTIN!"
                    color = "red"
                
                self.status_label.config(text=f"Sonuc: {txt}", fg=color)
                
                ans = messagebox.askyesno("Oyun Bitti", f"{txt}\nTekrar oynamak ister misin?")
                if ans:
                    self.send_json({"type": "REMATCH"})
                    self.status_label.config(text="Cevap bekleniyor...", fg="blue")
                else:
                    self.on_closing()

            elif msg_type == 'REMATCH_REQUEST':
                ans = messagebox.askyesno("Rematch", "Rakip tekrar oynamak istiyor. Kabul ediyor musun?")
                if ans:
                     self.send_json({"type": "REMATCH"})
                else:
                     self.on_closing()

            elif msg_type == 'ERROR':
                err_msg = msg.get('msg')
                messagebox.showerror("Sunucu Hatasi", err_msg)
                
            elif msg_type == 'OPPONENT_LEFT':
                 info = msg.get('msg')
                 messagebox.showwarning("Oyun Bitti", info)
                 self.root.destroy()

        except Exception as e:
            print(f"Mesaj Isleme Hatasi: {e}")

    def update_board_ui(self, board, next_turn):
        for i, val in enumerate(board):
            text = val if val else ""
            self.board_buttons[i].config(text=text)
            
            if val == 'X':
                self.board_buttons[i].config(fg="blue")
            elif val == 'O':
                self.board_buttons[i].config(fg="red")
        
        if self.my_turn:
            self.status_label.config(text=f"Sira SENDE ({self.symbol})", fg="green")
        else:
             self.status_label.config(text=f"Rakip Bekleniyor ({'X' if self.symbol=='O' else 'O'})...", fg="black")

    def on_closing(self):
        if self.running:
            try:
                self.send_json({"type": "EXIT"})
                self.running = False
                self.sock.close()
            except:
                pass
        self.root.destroy()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multiplayer Tic-Tac-Toe Client")
    parser.add_argument("--host", default=None, help="Sunucu IP")
    parser.add_argument("--port", type=int, default=None, help="Sunucu Port")
    parser.add_argument("--name", default=None, help="Oyuncu Ismi")
    
    args = parser.parse_args()
    
    root = tk.Tk()
    client = TicTacToeClient(root, args=args)
    root.mainloop()

#!/usr/bin/env python3
# Proje 03 - Ag Araclari (Main GUI) TOFIG VALIYEV - 2020555303
# Bu dosya tum modulleri birlestirir.

import tkinter as tk
from tkinter import messagebox
import subprocess
import os
import sys
import threading
from module_broadcast import BroadcastListener, send_broadcast

class NetworkToolkitApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ag Araclari Seti - Proje 03")
        self.root.geometry("400x700")
        
        # Baslik
        lbl_title = tk.Label(root, text="Ag Araclari Menusu", font=("Arial", 16, "bold"))
        lbl_title.pack(pady=20)
        
        # Butonlar
        self.create_button("A. Port Tarayici", "module_port_scanner.py")
        self.create_button("B. Cihaz Tarayici", "module_device_scanner.py")
        self.create_button("C. Dosya Transferi", "module_file_transfer.py")
        self.create_button("D. Web Crawler", "module_web_crawler.py")
        self.create_button("E. Wikipedia Ozet", "module_wikipedia.py")
        
        # Broadcast Gonderme Alani
        frame_bc = tk.LabelFrame(root, text="Broadcast Mesaj Gonder", padx=10, pady=10)
        frame_bc.pack(fill="x", padx=20, pady=20)
        
        self.entry_bc = tk.Entry(frame_bc)
        self.entry_bc.pack(fill="x", pady=5)
        
        btn_send = tk.Button(frame_bc, text="Gonder", command=self.send_bc_message, bg="#4CAF50", fg="white")
        btn_send.pack()

        # Broadcast Dinleyicisini Baslat
        self.listener = BroadcastListener(callback=self.show_popup)
        self.listener.start()
        
        # Kapanirken dinleyiciyi durdur
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_button(self, text, script_name):
        btn = tk.Button(self.root, text=text, width=30, height=2, 
                        command=lambda: self.run_module(script_name))
        btn.pack(pady=5)

    def run_module(self, script_name):
        """
        Secilen modulu yeni bir terminal penceresinde acar.
        """
        if not os.path.exists(script_name):
            messagebox.showerror("Hata", f"{script_name} bulunamadi!")
            return
            
        try:
            # Windows icin yeni CMD penceresi
            if sys.platform == "win32":
                subprocess.Popen(f'start cmd /k python "{script_name}"', shell=True)
            else:
                # Basitlik icin python'u cagiriyoruz
                subprocess.Popen(['python3', script_name])
        except Exception as e:
            messagebox.showerror("Hata", f"Modul acilamadi: {e}")

    def send_bc_message(self):
        msg = self.entry_bc.get()
        if msg:
            send_broadcast(msg)
            self.entry_bc.delete(0, tk.END)

    def show_popup(self, message, sender):
        """
        Broadcast mesaji gelince calisir.
        Tkinter thread-safe olmadigi icin after ile ana thread'e atiyoruz.
        """
        self.root.after(0, lambda: messagebox.showinfo("Yeni Broadcast Mesaji", f"Gonderen: {sender}\nMesaj: {message}"))

    def on_closing(self):
        if messagebox.askokcancel("Cikis", "Programdan cikmak istiyor musunuz?"):
            self.listener.stop()
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = NetworkToolkitApp(root)
    root.mainloop()

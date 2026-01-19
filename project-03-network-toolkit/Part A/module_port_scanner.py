#!/usr/bin/env python3
# Modul A: Port Tarayici / Servis Kesifi  TOFIG VALIYEV - 2020555303
# Kaynak: hafta04/04-scan_active_machines.py ve genel socket ornekleri

import socket
import sys
import time

def scan_ports(target_ip, start_port, end_port):
    """
    Belirtilen IP ve port araliginda acik portlari ve servislerin ismini bulur.
    """
    print(f"\n--- Port Taramasi Basliyor: {target_ip} ({start_port}-{end_port}) ---")
    start_time = time.time()
    
    try:
        # IP adresini dogrula
        target_ip = socket.gethostbyname(target_ip)
    except socket.gaierror:
        print("Hata: Gecersiz IP adresi veya alan adi.")
        return

    open_ports = []
    
    for port in range(start_port, end_port + 1):
        # Soket olustur
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        socket.setdefaulttimeout(0.5) # Bekleme suresi kisa olsun
        
        # Baglanmayi dene
        result = s.connect_ex((target_ip, port))
        
        if result == 0:
            # Port aciksa servis ismini bul
            try:
                service = socket.getservbyport(port)
            except:
                service = "Bilinmiyor"
            
            print(f"Port {port} Acik - Servis: {service}")
            open_ports.append((port, service))
        
        s.close()

    duration = time.time() - start_time
    print(f"\nTarama Tamamlandi! Gecen sure: {duration:.2f} saniye")
    print(f"Toplam {len(open_ports)} acik port bulundu.")

if __name__ == "__main__":
    # Test icin
    target = input("Hedef IP: ")
    s_port = int(input("Baslangic Portu: "))
    e_port = int(input("Bitis Portu: "))
    scan_ports(target, s_port, e_port)

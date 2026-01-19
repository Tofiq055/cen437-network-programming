#!/usr/bin/env python3  
# Modul B: Ag Cihazi Tarayicisi TOFIG VALIYEV - 2020555303
# Kaynak: hafta04/04-scan_active_machines.py

import os
import platform
import socket
import threading
from concurrent.futures import ThreadPoolExecutor

def get_my_ip():
    """Kendi IP adresimizi bulur."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Google DNS'e baglanarak IP'yi ogren
        s.connect(('8.8.8.8', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def ping_host(ip):
    """
    Bir IP adresine ping atar ve aktif olup olmadigini doner.
    """
    # Isletim sistemine gore ping komutu
    param = '-n' if platform.system().lower() == 'windows' else '-c'
    command = ['ping', param, '1', ip]
    
    # Komutu calistir ve ciktisini gizle
    # Windows'ta bazen ping basarili olsa da error code donebilir, 
    # bu yuzden ciktiyi kontrol etmek daha saglam ama basitlik icin exit code kullanalim.
    try:
        # subprocess.call kullanarak ciktiyi dev/null'a gonderelim
        if platform.system().lower() == 'windows':
             response = os.system(f"ping {param} 1 -w 500 {ip} > nul")
        else:
             response = os.system(f"ping {param} 1 -W 1 {ip} > /dev/null 2>&1")
             
        if response == 0:
            return ip
    except:
        pass
    return None

def scan_network(subnet):
    """
    Verilen subnet icindeki tum cihazlari tarar.
    Ornek subnet: '192.168.1.'
    """
    print(f"\n--- Ag Taramasi Basliyor: {subnet}1 - {subnet}254 ---")
    active_hosts = []
    
    # Thread havuzu ile hizlica tarama yapalim (1-254 arasi)
    with ThreadPoolExecutor(max_workers=50) as executor:
        results = []
        for i in range(1, 255):
            ip = f"{subnet}{i}"
            results.append(executor.submit(ping_host, ip))
            
        for future in results:
            result = future.result()
            if result:
                print(f"Aktif Cihaz Bulundu: {result}")
                active_hosts.append(result)
                
    print(f"\nTarama Bitti. Toplam {len(active_hosts)} cihaz bulundu.")
    return active_hosts

if __name__ == "__main__":
    current_ip = get_my_ip()
    print(f"Senin IP Adresin: {current_ip}")
    
    # Subneti tahmin et (son noktadan onceki kisim)
    suggested_subnet = ".".join(current_ip.split('.')[:-1]) + "."
    
    inp = input(f"Taranacak Subnet (Varsayilan: {suggested_subnet}): ")
    target_subnet = inp if inp else suggested_subnet
    
    scan_network(target_subnet)

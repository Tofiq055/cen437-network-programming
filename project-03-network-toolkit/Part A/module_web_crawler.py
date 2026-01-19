#!/usr/bin/env python3
# Modul D: Web Crawler / Link Indirici TOFIG VALIYEV - 2020555303
# Kaynak: hafta06/03-crawler.py 

import requests
from bs4 import BeautifulSoup
import os
import urllib.parse

def crawl_and_download(url, extension):
    """
    Verilen URL'deki linkleri tarar ve istenen uzantiya sahip dosyalari indirir.
    """
    print(f"\n--- Tarama Baslatiliyor: {url} ---")
    print(f"Aranan Uzanti: {extension}")
    
    download_dir = "downloaded_files"
    if not os.path.exists(download_dir):
        os.makedirs(download_dir)

    try:
        # Web sayfasini indir
        response = requests.get(url, timeout=5)
        if response.status_code != 200:
            print(f"Hata: Sayfaya erisilemedi. Durum Kodu: {response.status_code}")
            return

        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Tum linkleri bul (a etiketleri ve img etiketleri)
        tags = soup.find_all(['a', 'img'])
        
        found_links = []
        
        for tag in tags:
            link = tag.get('href') or tag.get('src')
            if not link:
                continue
                
            # Tam URL'yi olustur
            full_url = urllib.parse.urljoin(url, link)
            
            # Uzanti kontrolu
            if full_url.endswith(extension) or extension == "*":
                found_links.append(full_url)
                print(f"Buldum: {full_url}")
                
                # Dosyayi indir
                try:
                    filename = os.path.join(download_dir, os.path.basename(full_url))
                    # Eger isim yoksa rastgele ver
                    if not os.path.basename(full_url):
                        filename = os.path.join(download_dir, "file_download")

                    print(f"  -> Indiriliyor: {filename}...")
                    file_resp = requests.get(full_url, stream=True)
                    with open(filename, 'wb') as f:
                        for chunk in file_resp.iter_content(chunk_size=8192):
                            f.write(chunk)
                    print("  -> Indirme Basarili!")
                except Exception as e:
                    print(f"  -> Indirme Hatasi: {e}")

        print(f"\nIslem Tamamlandi. Toplam {len(found_links)} dosya/link bulundu.")

    except Exception as e:
        print(f"Genel Hata: {e}")

if __name__ == "__main__":
    url = input("Web Sayfasi Adresi (URL): ")
    if not url.startswith("http"):
        url = "http://" + url
        
    ext = input("Aranan Dosya Uzantisi (Ornek: .jpg, .pdf veya hepsi icin *): ")
    crawl_and_download(url, ext)

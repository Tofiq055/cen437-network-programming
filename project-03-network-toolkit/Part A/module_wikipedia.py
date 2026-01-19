import warnings
import wikipedia
#TOFIG VALIYEV - 2020555303
# BS4 uyarisini gizle
warnings.filterwarnings("ignore", category=UserWarning, module='wikipedia')

def get_wiki_summary(keyword, lang='en'):
    """
    Verilen anahtar kelime icin Wikipedia'dan ozet ceker.
    Varsayilan dil Ingilizce'dir (en), Turkce icin 'tr' yapilabilir.
    """
    print(f"\n--- Wikipedia Aramasi: '{keyword}' ({lang}) ---")
    
    # Dili ayarla
    wikipedia.set_lang(lang)
    
    try:
        # Ozeti getir (ilk 3 cumle)
        summary = wikipedia.summary(keyword, sentences=3)
        print("\n--- Ozet ---")
        print(summary)
        print("-" * 20)
        return True
        
    except wikipedia.exceptions.DisambiguationError as e:
        print("\nHata: Birden fazla sonuc bulundu (Karmasiklik).")
        print("Lutfen daha detayli arayin. Olasiliklar:")
        # Ilk 5 secenegi goster
        for option in e.options[:5]:
            print(f"- {option}")
        return False
            
    except wikipedia.exceptions.PageError:
        print("\nHata: Sayfa bulunamadi. Yazimi kontrol edin.")
        return False
        
    except Exception as e:
        print(f"\nHata: {e}")
        return False

if __name__ == "__main__":
    while True:
        print("\n" + "="*40)
        kw = input("Aranacak Konu (Cikis icin 'q'): ").strip()
        if not kw:
            continue
        if kw.lower() == 'q':
            print("Cikiliyor...")
            break
            
        # Dil secimi (opsiyonel)
        l = input("Dil (en/tr) [Varsayilan: en]: ").strip()
        if not l:
            l = 'en'
            
        get_wiki_summary(kw, l)

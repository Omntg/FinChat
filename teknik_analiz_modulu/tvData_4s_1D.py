from tvDatafeed import TvDatafeed, Interval
import pandas as pd
import json
import requests
import re
import os

# --- ADIM 1: GİRİŞ YAPILANDIRMASI (Gelişmiş Session Yönetimi) ---
print("🚀 TradingView bağlantısı başlatılıyor...")

session_id = None
auth_token = None
cookies = {}
user_agent = 'Mozilla/5.0'

# 1. secrets.json'dan Verileri Oku
try:
    if os.path.exists("secrets.json"):
        with open("secrets.json", "r") as f:
            secrets = json.load(f)
            session_id = secrets.get("sessionid")
            cookies = secrets.get("cookies", {})
            user_agent = secrets.get("user_agent", user_agent)
            print("✅ 'secrets.json' dosyasından veriler okundu.")
    else:
        # GitHub Workflow ortamı için
        session_id = os.environ.get("TV_SESSION_ID")
        # GitHub ortamında cookies ve user_agent'ı env'den almak zor olabilir,
        # bu yüzden en azından session_id varsa basit cookie yapısı kuralım.
        if session_id:
            cookies = {'sessionid': session_id}
            print("✅ Ortam değişkenlerinden (ENV) Session ID okundu.")
except Exception as e:
    print(f"⚠️ Secrets okunurken hata: {e}")

# 2. Çerezleri kullanarak Auth Token al
if cookies:
    try:
        headers = {
            'User-Agent': user_agent,
            # 'Cookie' başlığını requests kütüphanesi 'cookies' parametresiyle halleder
        }
        print("🌍 Auth Token almak için TradingView'e bağlanılıyor...")
        response = requests.get("https://www.tradingview.com/", headers=headers, cookies=cookies, timeout=10)
        
        if response.status_code == 200:
            # HTML içinden auth_token'ı regex ile bul (Genişletilmiş Regex - IDE dostu)
            # Üçlü tırnak kullanarak hem tek hem çift tırnakları sorunsuz yakalarız
            match = re.search(r"""["']auth_token["']\s*:\s*["'](.*?)["']""", response.text)
            
            if match:
                auth_token = match.group(1)
                print("✅ Auth Token başarıyla çekildi.")
            else:
                print("❌ Auth Token HTML içinde bulunamadı.")
                # Hata ayıklama için HTML'i kaydet
                with open("debug.html", "w", encoding="utf-8") as f:
                    f.write(response.text)
                print("ℹ️  Sayfa kaynağı 'debug.html' dosyasına kaydedildi.")
                
                # Belki kullanıcı adı ile kontrol edelim (Giriş başarılı mı?)
                if "osmantguzel1905" in response.text:
                    print("✅ Kullanıcı adı sayfada bulundu (Giriş Başarılı), ancak token farklı bir yerde.")
                else:
                    print("⚠️ Kullanıcı adı sayfada bulunamadı (Giriş Başarısız Olabilir).")

        else:
            print(f"❌ TradingView bağlantı hatası: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Auth Token alma hatası: {e}")

# 3. TvDatafeed Nesnesini Başlat
tv = TvDatafeed() 

if auth_token:
    tv.token = auth_token
    print("🔓 Giriş Yapılmış Mod (Authenticated) aktif edildi.")
else:
    print("⚠️ UYARI: Auth Token alınamadı. Misafir modunda (Gecikmeli/Kısıtlı) çalışılacak.")

# --- ADIM 2: HİSSE SENEDİ LİSTESİ VE PARAMETRELER ---
# Verileri çekilecek hisse senetlerinin sembolleri
hisse_listesi = [ 'XU100', 'A1CAP', 'A1YEN', 'AEFES', 'AGESA', 'AGHOL', 'AGYO', 'AHGAZ', 'AKBNK', 'AKFGY', 'AKGRT', 'AKMGY', 'AKSEN', 'AKSUE', 'ALBRK', 'ALCAR', 'ALKA', 'ALTIN', 'ANHYT', 'ANSGR', 'ARASE', 'ARDYZ', 'ASELS', 'ASTOR', 'ATAGY', 'ATATP', 'AVGYO', 'AYDEM', 'AYEN', 'AYGAZ', 'BAGFS', 'BAKAB', 'BASGZ', 'BESLR', 'BEYAZ', 'BIGCH', 'BIMAS', 'BNTAS', 'BOSSA', 'BRKSN', 'BRLSM', 'BRSAN', 'BRYAT', 'CCOLA', 'CEMTS', 'CIMSA', 'CLEBI', 'CRDFA', 'CWENE', 'DAPGM', 'DERIM', 'DESA', 'DESPC', 'DGATE', 'DOCO', 'DOFER', 'DOHOL', 'EBEBK', 'ECZYT', 'EDATA', 'EGEPO', 'EGGUB', 'EGPRO', 'EKGYO', 'ELITE', 'EMKEL', 'ENERY', 'ENJSA', 'ENKAI', 'EREGL', 'EUPWR', 'EUREN', 'FMIZP', 'FORTE', 'FROTO', 'FZLGY', 'GARAN', 'GARFA', 'GEDZA', 'GENIL', 'GENTS', 'GESAN', 'GIPTA', 'GLCVY', 'GLDTR', 'GLRMK', 'GLYHO', 'GMSTR', 'GMTAS', 'GOKNR', 'GRSEL', 'GRTHO', 'GUBRF', 'GWIND', 'HALKB', 'HLGYO', 'HTTBT', 'HUNER', 'INDES', 'ISCTR', 'ISDMR', 'ISFIN', 'ISGSY', 'ISGYO', 'ISKPL', 'ISMEN', 'KATMR', 'KCAER', 'KCHOL', 'KLKIM', 'KLMSN', 'KLSYN', 'KOZAA', 'KOZAL', 'KRDMA', 'KRDMD', 'KRONT', 'KRPLS', 'KRSTL', 'LIDER', 'LIDFA', 'LILAK', 'LINK', 'LKMNH', 'LOGO', 'LYDYE', 'MACKO', 'MAGEN', 'MAKTK', 'MARBL', 'MAVI', 'MERIT', 'METUR', 'MGROS', 'MIATK', 'MNDRS', 'MOBTL', 'MPARK', 'MRGYO', 'MTRKS', 'NTGAZ', 'NTHOL', 'NUHCM', 'OBASE', 'ODAS', 'OFSYM', 'ONCSM', 'ORGE', 'OTKAR', 'OYAKC', 'OYYAT', 'OZGYO', 'OZSUB', 'PAGYO', 'PAPIL', 'PASEU', 'PATEK', 'PETUN', 'PGSUS', 'PINSU', 'PLTUR', 'PNLSN', 'PRKME', 'PSDTC', 'QUAGR', 'RNPOL', 'RYGYO', 'RYSAS', 'SAHOL', 'SANEL', 'SAYAS', 'SDTTR', 'SELGD', 'SISE', 'SKBNK', 'SMART', 'SRVGY', 'SUNTK', 'SUWEN', 'TABGD', 'TARKM', 'TATGD', 'TAVHL', 'TBORG', 'TCELL', 'TEZOL', 'THYAO', 'TLMAN', 'TMPOL', 'TNZTP', 'TRCAS', 'TRGYO', 'TSKB', 'TTKOM', 'TUKAS', 'TUPRS', 'TURSG', 'ULKER', 'ULUUN', 'VAKBN', 'VERUS', 'YGGYO', 'YKBNK', 'YUNSA', 'YYLGD', 'ZRGYO'
, 'GMSTR', 'TRMET', 'TRALT', "XUSIN",    # BIST INDUSTRIALS
                "XUHIZ",    # BIST SERVICES
        "XUMAL",    # BIST FINANCIALS
        "XUTEK",    # BIST TECHNOLOGY
        
        "XBANK",    # BIST BANKS
        "XAKUR",    # BIST BROKERAGE HOUSES
        "XBLSM",    # BIST INF. TECHNOLOGY
        "XELKT",    # BIST ELECTRICITY
        "XFINK",    # BIST LEASING FACTORING
        "XGMYO",    # BIST REAL EST. INV. TRUSTS
        
        "XGIDA",    # BIST FOOD BEVERAGE
        "XHOLD",    # BIST HOLD. AND INVESTMENT
        "XILTM",    # BIST TELECOMMUNICATION
        "XINSA",    # BIST CONSTRUCTION
        "XKAGT",    # BIST WOOD PAPER PRINTING
        "XKMYA",    # BIST CHEM. PETROL PLASTIC
        "XMADN",    # BIST MINING
        "XYORT",    # BIST INVESTMENT TRUSTS
        "XMANA",    # BIST BASIC METAL
      
        "XSGRT",    # BIST INSURANCE
        "XSPOR",    # BIST SPORTS
        "XTAST",    # BIST NONMETAL MIN. PRODUCT
        "XTEKS",    # BIST TEXTILE LEATHER
        "XTCRT",    # BIST W. AND RETAIL TRADE
        "XTRZM",    # BIST TOURISM  
]

# Veri çekme parametreleri
borsa = 'BIST'
zaman_araligi = Interval.in_4_hour  # Sadece 4 saatlik veri çekilecek
bar_sayisi = 4000  # Her hisse için çekilecek veri sayısı

# --- ADIM 3: 4 SAATLİK VERİLERİ ÇEK VE BİRLEŞTİR ---
tum_veriler = []

print("\n--- 4 Saatlik veriler çekiliyor ---")
for sembol in hisse_listesi:
    print(f"İşleniyor: {sembol}...", end=" ")
    try:
        # Her hisse için veriyi çek
        df = tv.get_hist(symbol=sembol, exchange=borsa, interval=zaman_araligi, n_bars=bar_sayisi)

        # Veri boş değilse, işlemlere başla
        if df is not None and not df.empty:
            # Index'i (tarih) bir sütuna dönüştür
            df_sira = df.reset_index()

            # 1. Gerekli sütunları seçerek yeni bir DataFrame oluştur
            df_yeni = df_sira[['datetime', 'open', 'high', 'low', 'close', 'volume']].copy()
            
            # 2. Hisse sembolünü içeren 'symbol' sütununu ekle.
            df_yeni['symbol'] = sembol

            # 3. Sütunları istenen isimlerle yeniden adlandır
            df_yeni.rename(columns={
                'datetime': 'date',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            }, inplace=True)

            # 4. Sütunları istenen sıraya getir
            df_yeni = df_yeni[['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']]
            
            # Hazırlanan veriyi listeye ekle
            tum_veriler.append(df_yeni)
            print(f"✅")
        else:
            print(f"⚠️ Veri yok.")

    except Exception as e:
        print(f"❌ Hata: {e}")

# --- ADIM 4: KAYDETME VE GÜNLÜĞE ÇEVİRME ---
if tum_veriler:
    print("\nVeriler işleniyor...")
    # 1. 4 Saatlik veriyi birleştir
    df_4s = pd.concat(tum_veriler, ignore_index=True)

    try:
        # 4 Saatlik veriyi kaydet
        df_4s.to_csv('4s_data.csv', index=False)
        print(f"🎉 4 Saatlik veriler '4s_data.csv' dosyasına kaydedildi.")

        # 2. Günlük veriye dönüştür (Resample)
        print("Günlük veriler hesaplanıyor...")
        
        # Tarih sütununu datetime objesine çevir (garanti olsun)
        df_4s['date'] = pd.to_datetime(df_4s['date'])

        # Hisse bazında ve Günlük (D) frekanslarda grupla
        # High -> max, Low -> min, Close -> last (son kapanış), Volume -> sum
        df_gunluk = df_4s.groupby(['symbol', pd.Grouper(key='date', freq='D')]).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        })

        # Gruplama sonrası oluşan MultiIndex'i düzelt ve NaN (haftasonu vs) olanları temizle
        df_gunluk = df_gunluk.dropna().reset_index()

        # Sütun sırasını garantiye al
        df_gunluk = df_gunluk[['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']]

        # Günlük veriyi kaydet
        df_gunluk.to_csv('1D_data.csv', index=False)
        print(f"🎉 Günlük veriler (türetilmiş) '1D_data.csv' dosyasına kaydedildi.")

    except Exception as e:
        print(f"❌ Dosya işlemleri sırasında hata oluştu: {e}")
else:
    print("\nHiçbir veri çekilemedi.")

print("\n✅ Tüm işlemler tamamlandı.")
from isyatirimhisse import fetch_financials
import pandas as pd
from datetime import datetime
import time
import os

def sort_date_columns(df):
    """
    DataFrame sütunlarını (Symbol, itemCode, itemDesc) sabit tutup,
    tarih sütunlarını (YYYY/MM) kronolojik sıraya göre dizer.
    """
    if df.empty:
        return df
        
    # Standart sütunlar (kütüphaneden dönen olası isimler)
    # Genelde: Symbol, Item Code, Item Description
    # Türkçe veya İngilizce olabilir, kontrol edelim.
    fixed_cols = [c for c in df.columns if '/' not in str(c)]
    date_cols = [c for c in df.columns if '/' in str(c)]
    
    # Tarih sütunlarını sıralama
    # YYYY/MM formatında olduğu varsayılıyor.
    # 2020/12 vs 2020/3 karşılaştırmasında ASCII sorunu yaşamamak için
    # MM kısmının tek hane olup olmadığını kontrol edip sıralamalıyız.
    
    def date_key(col_name):
        try:
            year, month = map(int, col_name.split('/'))
            return year * 100 + month
        except:
            return 0

    sorted_date_cols = sorted(date_cols, key=date_key)
    
    # Yeni sütun sırası
    new_columns = fixed_cols + sorted_date_cols
    
    # Mevcut df'de olmayan sütunları istemeden eklemeyelim (kesişim)
    final_cols = [c for c in new_columns if c in df.columns]
    
    return df[final_cols]

def fetch_group_data(symbols, group_id, max_retries=3):
    """
    Verilen sembol listesi için veri çeker.
    Dönüş: (başarılı_data_frame, başarısız_semboller_listesi)
    """
    current_year = datetime.now().year
    all_data = pd.DataFrame()
    failed_symbols = []
    
    if not symbols:
        return all_data, failed_symbols

    batch_size = 30
    
    for i in range(0, len(symbols), batch_size):
        batch_symbols = symbols[i:i+batch_size]
        batch_desc = f"{i+1}-{min(i+batch_size, len(symbols))}"
        print(f"  > Parti İşleniyor: {batch_desc} / {len(symbols)}")
        
        batch_data = None
        retry_count = 0
        success = False
        
        while retry_count < max_retries:
            try:
                batch_data = fetch_financials(
                    symbols=batch_symbols,
                    start_year=2020,
                    end_year=current_year,
                    exchange='TRY',
                    financial_group=str(group_id)
                )
                
                if isinstance(batch_data, pd.DataFrame) and not batch_data.empty:
                    # Başarılı
                    all_data = pd.concat([all_data, batch_data], ignore_index=True)
                    print(f"    ✓ {len(batch_data)} satır veri eklendi.")
                    success = True
                    break
                else:
                    # Kütüphane hata vermedi ama veri de dönmedi (None veya boş DF)
                    print(f"    ⚠ Bu parti için veri dönmedi (Boş).")
                    # Bu partideki hisseler muhtemelen başarısız oldu
                    break
                    
            except Exception as e:
                retry_count += 1
                print(f"    ✖ Hata (Deneme {retry_count}): {str(e)}")
                if retry_count < max_retries:
                    time.sleep(2 * retry_count)
                else:
                    print(f"    ✖ Parti başarısız.")
        
        if not success:
            # Başarısız olanları listeye ekle
            # Not: Eğer batch kısmen başarılıysa kütüphane dönenleri verir.
            # Ancak batch_data tamamen boşsa hepsi başarısızdır.
            # Kısmi başarı durumunda hangilerinin eksik olduğunu anlamak için
            # dönen 'Symbol' sütununa bakmak gerekir.
            
            if isinstance(batch_data, pd.DataFrame) and not batch_data.empty:
                # Kısmi veri varsa, dönmeyenleri bul
                returned_symbols = batch_data['Symbol'].unique() if 'Symbol' in batch_data.columns else []
                missing = [s for s in batch_symbols if s not in returned_symbols]
                failed_symbols.extend(missing)
            else:
                # Hiç veri yoksa hepsi başarısız
                failed_symbols.extend(batch_symbols)
        
        # API nezaketi
        time.sleep(1.5)
        
    return all_data, failed_symbols

def main():
    source_file = 'Sektor_Hisseleri_Guncel.csv'
    
    if not os.path.exists(source_file):
        print(f"Hata: '{source_file}' bulunamadı.")
        return

    print("Hisse listesi okunuyor...")
    try:
        df = pd.read_csv(source_file, sep=';', usecols=['BILESEN KODU', 'ENDEKS KODU'])
    except Exception as e:
        print(f"CSV okuma hatası: {e}")
        return

    df['BILESEN KODU'] = df['BILESEN KODU'].astype(str).str.strip()
    df['ENDEKS KODU'] = df['ENDEKS KODU'].astype(str).str.strip()

    # --- 1. Gruplama ---
    
    # Kullanıcının belirttiği 'kesinlikle Grup 2 olması gereken' hisseler
    # Bu hisseler endeks koduna bakılmaksızın Grup 2'ye alınacak.
    forced_group2_symbols = [
        'BRKVY', 'CRDFA', 'DOCO', 'DSTKF', 'GARFA', 'GLCVY', 'ISFIN', 
        'KTLEV', 'LIDFA', 'MARMR', 'SEKFK', 'SMRVA', 'ULUFA', 'VAKFA', 'VAKFN'
    ]
    
    # Grup 2 Sektörleri
    group2_sectors = ['XBANK', 'XSGRT']
    
    # Tüm hisseler
    all_symbols = sorted(df['BILESEN KODU'].unique().tolist())
    
    # Grup 2 Hisseleri (Sektör bazlı)
    g2_by_sector = df[df['ENDEKS KODU'].isin(group2_sectors)]['BILESEN KODU'].unique().tolist()
    
    # Grup 2 (Sektör + Zorunlu Liste)
    # set kullanarak tekrarları önlüyoruz
    symbols_g2 = sorted(list(set(g2_by_sector + forced_group2_symbols)))
    
    # Grup 1 Hisseleri (Tümü eksi Grup 2'dekiler)
    symbols_g1 = sorted(list(set(all_symbols) - set(symbols_g2)))

    print(f"Toplam Hisse: {len(all_symbols)}")
    print(f"Grup 1 Başlangıç Sayısı: {len(symbols_g1)}")
    print(f"Grup 2 Başlangıç Sayısı: {len(symbols_g2)}")

    # --- 2. Veri Çekme (Grup 1) ---
    print("\n=== Grup 1 (Sanayi/Hizmet) Verileri Çekiliyor ===")
    df_g1, failed_g1 = fetch_group_data(symbols_g1, 1)
    
    # Fallback Mantığı: Grup 1'de başarısız olanları Grup 2'de dene
    if failed_g1:
        print(f"\nGrup 1'de {len(failed_g1)} hisse için veri bulunamadı. Bunlar Grup 2 ile denenecek.")
        print(f"Aktarılanlar: {failed_g1}")
        symbols_g2.extend(failed_g1)
        # symbols_g2'yi tekrar sıralayıp unique yapalım (zaten yokturlar ama garanti olsun)
        symbols_g2 = sorted(list(set(symbols_g2)))

    # --- 3. Veri Çekme (Grup 2) ---
    print(f"\n=== Grup 2 (Banka/Sigorta/Finans) Verileri Çekiliyor (Toplam: {len(symbols_g2)}) ===")
    df_g2, failed_g2 = fetch_group_data(symbols_g2, 2)

    # --- 4. Kaydetme ---
    print("\n=== Dosyalara Yazılıyor ===")
    
    if not df_g1.empty:
        df_g1 = sort_date_columns(df_g1)
        try:
            with pd.ExcelWriter('Finansallar_Grup1.xlsx') as writer:
                df_g1.to_excel(writer, sheet_name='Grup1_Verileri', index=False)
            print("✓ Finansallar_Grup1.xlsx kaydedildi.")
        except Exception as e:
            print(f"✖ Grup 1 kaydetme hatası: {e}")
            
    if not df_g2.empty:
        df_g2 = sort_date_columns(df_g2)
        try:
            with pd.ExcelWriter('Finansallar_Grup2.xlsx') as writer:
                df_g2.to_excel(writer, sheet_name='Grup2_Verileri', index=False)
            print("✓ Finansallar_Grup2.xlsx kaydedildi.")
        except Exception as e:
            print(f"✖ Grup 2 kaydetme hatası: {e}")

    print("\nİşlem Tamamlandı.")

if __name__ == "__main__":
    main()
import pandas as pd
import json
import os
import numpy as np

def generate_master_json():
    print("🚀 Master JSON optimize edilerek oluşturuluyor...")
    
    files = {
        'ema': 'ema_score_results.csv',
        'momentum': 'momentum_score_results.csv',
        'reg': 'reg_score_results.csv',
        'liquidity': 'liquidity_score_results.csv',
        'sr': 'SR_4S.csv',
        'alpha': 'alpha_risk_results.csv'
    }
    
    dfs = {}
    
    # Dosyaları Oku
    for key, path in files.items():
        if os.path.exists(path):
            try:
                df = pd.read_csv(path)
                df.columns = [c.lower() for c in df.columns]
                if 'symbol' in df.columns:
                    df['symbol'] = df['symbol'].astype(str).str.upper().str.strip()
                    df = df.drop_duplicates(subset=['symbol'], keep='last')
                    dfs[key] = df
            except Exception as e:
                print(f"❌ Hata: {path} okunamadı. {e}")
        else:
            print(f"⚠️ Dosya bulunamadı: {path}")

    if not dfs:
        return

    # Ana DataFrame Merge
    all_symbols = set()
    for df in dfs.values():
        all_symbols.update(df['symbol'].unique())
    
    master_df = pd.DataFrame({'symbol': list(all_symbols)})
    for key, df in dfs.items():
        master_df = master_df.merge(df, on='symbol', how='left', suffixes=('', f'_{key}'))

    json_output = []
    
    # --- AKILLI VERİ FORMATLAYICI ---
    def get_val(row, col_name, default=None, fmt='float'):
        """
        fmt: 'float' (2 decimal), 'score' (1 decimal), 'int' (no decimal), 'raw' (as is)
        """
        if col_name not in row:
            return default
        val = row[col_name]
        
        if pd.isna(val) or val is None:
            return default
            
        try:
            if fmt == 'int':
                return int(val)
            elif fmt == 'score':
                return round(float(val), 1)
            elif fmt == 'float':
                return round(float(val), 2)
            else:
                return val
        except:
            return val

    for _, row in master_df.iterrows():
        # Tarih ve Fiyat (Öncelik sırasına göre)
        date = get_val(row, 'date', fmt='raw') or get_val(row, 'date_momentum', fmt='raw')
        close = get_val(row, 'close', fmt='float') or get_val(row, 'close_momentum', fmt='float')
        
        item = {
            "1_VARLIK_KIMLIK": {
                "Sembol": get_val(row, 'symbol', fmt='raw'),
                "Analiz_Tarihi": date,
                "Son_Fiyat": close
            },
            
            "2_TREND_GIDISATI_EMA": {
                "Yorum_Rehberi": "Delta negatifse (-), yüksek skor bile risklidir.",
                "Genel_Trend_Skoru": get_val(row, 'ema_score', fmt='score'),
                "Trend_Skoru_Degisimi_1Hafta": get_val(row, 'ema_score_delta', fmt='score'),
                "Trend_Etiketi": get_val(row, 'ema_label', fmt='raw'),
                "Bilesenler": {
                    "Siralama_Kalitesi": get_val(row, 'sequencing_score', fmt='score'),
                    "Trend_Egimi_Skoru": get_val(row, 'slope_score', fmt='score'),
                    "Ham_Egim_Yuzdesi": get_val(row, 'weighted_slope_pct', fmt='float'),
                    "Makas_Genisligi_Skor": get_val(row, 'spread_score', fmt='score'),
                    "Ham_Ortalama_Makas_Yuzdesi": get_val(row, 'avg_spread_pct', fmt='float'),
                    "Trend_Yasi_Bar": get_val(row, 'bars_in_sequence', fmt='int')
                }
            },
            
            "3_MOMENTUM_VE_IVME": {
                "Yorum_Rehberi": "Anomali (Z-Score) yüksekse ve yön aşağıysa 'Çöküş', yön yukarıysa 'Ralli'dir.",
                "Genel_Momentum_Skoru": get_val(row, 'momentum_score', fmt='score'),
                "Momentum_Skoru_Degisimi_1Hafta": get_val(row, 'momentum_score_delta', fmt='score'),
                "Momentum_Etiketi": get_val(row, 'momentum_label', fmt='raw'),
                "Bilesenler": {
                    "Kisa_Vade_Guc": get_val(row, 'a_score', fmt='float'),
                    "Ivme_Anomalis_Z": get_val(row, 'accel_z', fmt='float'),
                    "Hizlanma_Skoru": get_val(row, 'd_score', fmt='float')
                },
                "Yorgunluk_Gostergeleri": {
                    "Zirveye_Yakinlik_120G": get_val(row, 'run_pct_120', fmt='float'),
                    "Ortalamadan_Sapma_20G": get_val(row, 'dist20', fmt='float')
                }
            },
            
            "4_DINAMIK_KANAL_ANALIZI_REGRESYON": {
                "Yorum_Rehberi": "Kanal Dinamiktir. Delta negatifse kanal yapısı (disiplini) bozuluyordur.",
                "KISA_VADE": {
                    "Kanal_Yonu_Sinyali": get_val(row, 'reg_label_short', fmt='raw'),
                    "Trend_Kalite_Skoru": get_val(row, 'reg_score_short', fmt='score'),
                    "Trend_Kalite_Degisimi": get_val(row, 'reg_score_delta_short', fmt='score'),
                    "Korelasyon_Pearson": get_val(row, 'pearson_r_short', fmt='float'),
                    "Egim_Yuzde": get_val(row, 'reg_slope_pct_short', fmt='float'),
                    "Kanaldaki_Konum": get_val(row, 'reg_pos_short', fmt='float'),
                    "Kanal_Genisligi_Spread": get_val(row, 'reg_spread_pct_short', fmt='float')
                },
                "ORTA_VADE": {
                    "Kanal_Yonu_Sinyali": get_val(row, 'reg_label_mid', fmt='raw'),
                    "Trend_Kalite_Skoru": get_val(row, 'reg_score_mid', fmt='score'),
                    "Trend_Kalite_Degisimi": get_val(row, 'reg_score_delta_mid', fmt='score'),
                    "Egim_Yuzde": get_val(row, 'reg_slope_pct_mid', fmt='float'),
                    "Kanaldaki_Konum": get_val(row, 'reg_pos_mid', fmt='float')
                },
                "UZUN_VADE": {
                    "Kanal_Yonu_Sinyali": get_val(row, 'reg_label_long', fmt='raw'),
                    "Trend_Kalite_Skoru": get_val(row, 'reg_score_long', fmt='score'),
                    "Trend_Kalite_Degisimi": get_val(row, 'reg_score_delta_long', fmt='score'),
                    "Egim_Yuzde": get_val(row, 'reg_slope_pct_long', fmt='float'),
                    "Kanaldaki_Konum": get_val(row, 'reg_pos_long', fmt='float')
                }
            },
            
            "5_GUVEN_VE_LIKIDITE": {
                "Yorum_Rehberi": "Fiyat düşerken Hacim/Likidite artıyorsa bu güven değil, kaçıştır.",
                "Genel_Likidite_Skoru": get_val(row, 'liquidity_score', fmt='score'),
                "Likidite_Skoru_Degisimi": get_val(row, 'liquidity_score_delta', fmt='score'),
                "Likidite_Etiketi": get_val(row, 'liquidity_label', fmt='raw'),
                "Ham_Veriler": {
                    "Ortalama_Hacim_TL": get_val(row, 'avg_turnover', fmt='int'), # Büyük sayı, küsurat atıldı
                    "Hacim_Istikrari_CV": get_val(row, 'vol_cv', fmt='float')
                },
                "Goreceli_Konum": {
                    "Hacim_Siralama": get_val(row, 'score_turnover', fmt='int'), # Sıralama tam sayı yeterli
                    "Derinlik_Siralama": get_val(row, 'score_amihud', fmt='int')
                }
            },
            
            "6_DESTEK_VE_DIRENC": {
                "Yorum_Rehberi": "Statik seviyelerdir. Fiyat bu seviyelere yaklaştığında tepki vermesi beklenir.",
                "Yakin_Destekler": {
                    "Destek_1_Orta": get_val(row, 'support_1_mid', fmt='float'),
                    "Destek_1_Guc": get_val(row, 'support_1_strength', fmt='int'),
                    "Destek_2_Orta": get_val(row, 'support_2_mid', fmt='float')
                },
                "Yakin_Direncler": {
                    "Direnc_1_Orta": get_val(row, 'resistance_1_mid', fmt='float'),
                    "Direnc_1_Guc": get_val(row, 'resistance_1_strength', fmt='int'),
                    "Direnc_2_Orta": get_val(row, 'resistance_2_mid', fmt='float')
                }
            },

            "7_RISK_VE_ALFA": {
                "Yorum_Rehberi": "Fon Yöneticisi Modülü. Volatiliteye göre risk ve Endekse (XU100) göre performans.",
                "Risk_Yonetimi": {
                    "Volatilite_ATR_14": get_val(row, 'atr_14', fmt='float'),
                    "Volatilite_Yuzde": get_val(row, 'atr_pct', fmt='float'),
                    "Onerilen_Stop_Loss": get_val(row, 'stop_loss_2atr', fmt='float')
                },
                "Goreceli_Performans_Alpha": {
                    "Alpha_1Hafta": get_val(row, 'alpha_1w', fmt='float'),
                    "Alpha_1Ay": get_val(row, 'alpha_1m', fmt='float')
                }
            }
        }
        json_output.append(item)
        
    # Kaydet
    output_file = 'final_analysis_payload.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(json_output, f, ensure_ascii=False, indent=2)
        
    print(f"✅ Optimize edilmiş Master JSON hazır: {output_file}")
    print(f"📊 İşlenen Sembol Sayısı: {len(json_output)}")

if __name__ == "__main__":
    generate_master_json()
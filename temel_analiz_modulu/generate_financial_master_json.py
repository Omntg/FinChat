import pandas as pd
import json
import os
import glob

def get_latest_financial_scores_file():
    """Finansal Skorlar CSV dosyasını bulur."""
    # Sabit dosya ismi
    fpath = "Finansal_Skorlar.csv"
    if os.path.exists(fpath):
        return fpath
    return None

def generate_financial_json():
    print("🚀 Finansal Analiz Master JSON oluşturuluyor...")
    
    csv_path = get_latest_financial_scores_file()
    if not csv_path:
        print("❌ Hata: 'Finansal_Skorlar_v4.2_Institutional_*.csv' formatında dosya bulunamadı.")
        return

    print(f"📂 Okunan Dosya: {csv_path}")
    
    try:
        # CSV'yi oku
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(f"❌ Dosya okuma hatası: {e}")
        return

    # Veri güvenliği için yardımcı fonksiyon
    def get_val(row, col):
        if col not in row:
            return None
        val = row[col]
        if pd.isna(val):
            return None
        return val

    json_output = []

    for _, row in df.iterrows():
        # llm_besleme_semasi.txt yapısına uygun mapping
        item = {
            "1_KIMLIK_VE_OZET": {
                "Hisse_Sembolu": get_val(row, "SYMBOL"),
                "Sektor_Kodu": get_val(row, "ENDEKS KODU"),
                "Genel_Skor": get_val(row, "Final_Score"),
                "Rating": get_val(row, "Rating"),
                "Veri_Guvenirligi": get_val(row, "Data_Completeness"),
                "Ana_Surucu_Guc": get_val(row, "Driver_Strength"),
                "Ana_Surucu_Zayiflik": get_val(row, "Driver_Weakness"),
                "Risk_Ozeti": get_val(row, "Risk_Summary")
            },
            "2_DETAYLI_SKOR_KARNESI": {
                "Skor_Karlilik": get_val(row, "S_Profitability"),
                "Skor_Buyume": get_val(row, "S_Growth"),
                "Skor_Likidite": get_val(row, "S_Liquidity"),
                "Skor_Borcluluk": get_val(row, "S_Solvency"),
                "Skor_Verimlilik": get_val(row, "S_Efficiency"),
                "Skor_Nakit_Akis_Kalitesi": get_val(row, "S_CashFlowQuality"),
                "Skor_Kazanc_Kalitesi": get_val(row, "S_EarningsQuality"),
                "Skor_Yonetim_Kalitesi": get_val(row, "S_ManagementQuality")
            },
            "3_OTORITE_MODELLERI": {
                "Piotroski_F_Score": get_val(row, "Piotroski_F"),
                "Altman_Z_Score": get_val(row, "Altman_Z"),
                "Beneish_M_Score": get_val(row, "Beneish_M")
            },
            "4_FINANSAL_ANALIZ_VE_YORUM": {
                "KARLILIK": {
                    "Yargi": get_val(row, "Profitability_Verdict"),
                    "ROE": get_val(row, "ROE"),
                    "ROE_Sektor_Kiyas": get_val(row, "Vs_Sector_ROE"),
                    "ROIC": get_val(row, "ROIC"),
                    "ROIC_Sektor_Kiyas": get_val(row, "Vs_Sector_ROIC"),
                    "Net_Marj": get_val(row, "NetMargin"),
                    "Net_Marj_Sektor_Kiyas": get_val(row, "Vs_Sector_NetMargin"),
                    "Brut_Marj": get_val(row, "GrossMargin")
                },
                "BUYUME": {
                    "Yargi": get_val(row, "Growth_Verdict"),
                    "Ciro_Buyumesi": get_val(row, "Revenue_Growth"),
                    "FAVOK_Buyumesi": get_val(row, "EBITDA_Growth"),
                    "Trend_Ciro": get_val(row, "Trend_Revenue"),
                    "Trend_Net_Kar": get_val(row, "Trend_NetIncome"),
                    "Trend_FAVOK": get_val(row, "Trend_EBITDA")
                },
                "BORCLULUK_VE_YAPI": {
                    "Yargi": get_val(row, "Solvency_Verdict"),
                    "Borc_Ozkaynak_Orani": get_val(row, "DebtToEquity"),
                    "Borc_Ozkaynak_Sektor_Kiyas": get_val(row, "Vs_Sector_DebtToEquity"),
                    "Net_Borc_FAVOK": get_val(row, "NetDebtToEBITDA"),
                    "Net_Borc_FAVOK_Sektor_Kiyas": get_val(row, "Vs_Sector_NetDebtToEBITDA"),
                    "Faiz_Karsilama_Orani": get_val(row, "InterestCoverage"),
                    "Trend_Net_Borc": get_val(row, "Trend_NetDebt"),
                    "Trend_Ozkaynak": get_val(row, "Trend_Equity")
                },
                "LIKIDITE_VE_NAKIT": {
                    "Yargi": get_val(row, "Liquidity_Verdict"),
                    "Cari_Oran": get_val(row, "CurrentRatio"),
                    "Cari_Oran_Sektor_Kiyas": get_val(row, "Vs_Sector_CurrentRatio"),
                    "Asit_Test_Orani": get_val(row, "QuickRatio"),
                    "Nakit_Donusum_Suresi": get_val(row, "CCC"),
                    "CCC_Sektor_Kiyas": get_val(row, "Vs_Sector_CCC")
                },
                "KALITE_METRIKLERI": {
                    "Faaliyet_Nakdi_Net_Kar_Orani": get_val(row, "OCF_to_NetIncome"),
                    "Serbest_Nakit_Marji": get_val(row, "FCF_Margin"),
                    "Tahakkuklar": get_val(row, "Accruals")
                }
            }
        }
        json_output.append(item)

    output_file = 'final_financial_analysis_payload.json'
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json_output, f, ensure_ascii=False, indent=2)
        print(f"✅ JSON Dosyası Başarıyla Oluşturuldu: {output_file}")
        print(f"📊 İşlenen Şirket Sayısı: {len(json_output)}")
    except Exception as e:
        print(f"❌ JSON kaydetme hatası: {e}")

if __name__ == "__main__":
    generate_financial_json()

# 📈 Profesyonel Teknik Analiz Veri Motoru (Data Engine)

Bu proje, BIST hisseleri için **Profesyonel Fon Yöneticisi** derinliğinde teknik analiz verisi üreten deterministik bir sistemdir.

**Görevi:** Ham piyasa verilerini işleyerek, LLM'lerin (ChatGPT, Claude, Gemini vb.) finansal analiz yapabilmesi için optimize edilmiş, zenginleştirilmiş ve yorumlanmaya hazır bir **JSON Veri Seti** üretmektir.

Bu modül anlık sorgu (tool) olarak çalışmaz. Periyodik olarak çalıştırılır ve statik bir veri havuzu oluşturur.

---

## 🚀 Kullanım (AI Coder İçin Talimat)

Bu modül, ana uygulamanızın **"Veri Besleyicisi"**dir.

### 1. Veriyi Üretin (Periyodik)
Günde bir kez veya piyasa kapanışında aşağıdaki komutu çalıştırarak veri setini güncelleyin:

```bash
run_pipeline.bat
```

Bu işlem sonucunda `final_analysis_payload.json` dosyası oluşur/güncellenir. Bu dosya, tüm hisselerin en güncel teknik karnesidir.

### 2. LLM'e Veriyi Besleyin (Runtime)
Kullanıcı bir hisse (örneğin "THYAO") sorduğunda:
1.  `final_analysis_payload.json` dosyasını okuyun.
2.  İçinden sadece ilgili hissenin (`THYAO`) objesini bulun.
3.  Bu objeyi ve yorumlama rehberi olan `technical_analysis_schema.txt` içeriğini LLM'e prompt olarak verin.

**Python Örneği (Lookup):**
```python
import json

def get_stock_data(symbol):
    symbol = symbol.upper()
    with open("final_analysis_payload.json", "r", encoding="utf-8") as f:
        data = json.load(f)
        
    # JSON listesinde ilgili hisseyi bul
    for item in data:
        if item['1_VARLIK_KIMLIK']['Sembol'] == symbol:
            return item
    return None
```

---

## 📂 Çıktı Dosyası Yapısı (`final_analysis_payload.json`)

JSON dosyası, her biri bir hisseyi temsil eden nesnelerden oluşan bir listedir. Veriler **LLM dostu** olması için yuvarlanmış ve sadeleştirilmiştir.

```json
[
  {
    "1_VARLIK_KIMLIK": { "Sembol": "THYAO", "Son_Fiyat": 272.5 },
    "2_TREND_GIDISATI_EMA": { "Genel_Trend_Skoru": 85.4, "Trend_Etiketi": "Güçlü trend" },
    "3_MOMENTUM_VE_IVME": { "Genel_Momentum_Skoru": 72.1, "Momentum_Etiketi": "Orta Momentum" },
    "4_DINAMIK_KANAL_ANALIZI_REGRESYON": { "KISA_VADE": { "Kanal_Yonu_Sinyali": "Yükselen" } },
    "5_GUVEN_VE_LIKIDITE": { "Likidite_Etiketi": "Çok Yüksek" },
    "6_DESTEK_VE_DIRENC": { 
        "Yakin_Destekler": { "Destek_1_Orta": 265.4, "Destek_1_Guc": 150 },
        "Yakin_Direncler": { "Direnc_1_Orta": 280.0, "Direnc_1_Guc": 90 }
    },
    "7_RISK_VE_ALFA": {
        "Risk_Yonetimi": { "Volatilite_Yuzde": 2.1, "Onerilen_Stop_Loss": 258.2 },
        "Goreceli_Performans_Alpha": { "Alpha_1Ay": 5.4 } // Pozitifse endeksi yenmiştir.
    }
  },
  ...
]
```

---

## 🏗️ Sistem Mimarisi

Sistem 5 ana finansal model kullanarak ham veriyi işler:

1.  **Veri Çekme:** TradingView'dan (`tvData_4s_1D.py`) tüm hisse ve endeks (`XU100` dahil) verilerini çeker.
2.  **Trend Analizi:** EMA Ribbon ve sıralama mantığı ile trendin gücünü puanlar (`calculate_ema_score.py`).
3.  **Momentum Analizi:** Hız, ivme ve aşırılıkları (Z-Score) ölçer (`calculate_momentum_score.py`).
4.  **Regresyon Analizi:** Fiyatın lineer kanallara uyumunu ve sapmasını ölçer (`calculate_reg_score.py`).
5.  **Likidite Analizi:** Hacim derinliği ve fiyat etkisi (Amihud) analizi yapar (`calculate_liquidity_score.py`).
6.  **Destek/Direnç:** Pivot noktalarını ve önemli statik seviyeleri belirler (`SR.py`).
7.  **Risk & Alpha:** Volatilite (ATR) ve Endekse göre performansı (Alpha) hesaplar (`calculate_alpha_risk.py`).

Son adımda `generate_master_json.py` tüm bu analizleri tek bir JSON dosyasında birleştirir.

---

## 🛠️ Gereksinimler

*   Python 3.8+
*   Kütüphaneler: `pandas`, `numpy`, `tvDatafeed`, `requests`
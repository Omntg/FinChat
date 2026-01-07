# Temel Finansal Analiz Modülü (Fundamental Analysis Module) - Entegrasyon Kılavuzu

Bu modül, Borsa İstanbul (BIST) şirketleri için **Derinlemesine Finansal Sağlık Analizi** yapan otonom bir sistemdir.
Şirketlerin bilançolarını çeker, 5 dönemlik trend analizi yapar, sektörel kıyaslama (benchmarking) uygular ve **LLM (Large Language Model) tarafından yorumlanmaya hazır** zenginleştirilmiş veri seti üretir.

## 🎯 Modülün Amacı
Yatırım karar mekanizmasının "Şirket Seçimi ve Değerleme" katmanını oluşturmaktır.
*   **Girdi:** KAP/Bilanço Verileri (Ciro, Net Kâr, Borç, Nakit Akışı vb.).
*   **İşlem:** Piotroski, Altman-Z, Beneish M skorlamaları, Sektör Medyan Kıyaslaması, Trend Analizi.
*   **Çıktı:** `final_financial_analysis_payload.json` (LLM'e Gidecek Ham Veri).

---

## 🤖 AI Coder & Master Agent İçin Entegrasyon Kuralları (KRİTİK)

Bu modülü kullanan ana yapay zeka asistanı aşağıdaki kurallara **kesinlikle uymalıdır**:

1.  **SADECE OKU (READ-ONLY):**
    *   Ana asistanın görevi **hesaplama yapmak değildir**.
    *   Asla `scoring_fa.py` veya `Finansal_Veri.py` scriptlerini çalıştırmayın. Bu scriptler sadece yönetici tarafından veri güncelleme dönemlerinde (3 ayda bir) çalıştırılır.
    *   Tek veri kaynağınız: `final_financial_analysis_payload.json` dosyasıdır.

2.  **SEÇİCİ VERİ AKTARIMI (SELECTIVE FEEDING):**
    *   `final_financial_analysis_payload.json` dosyası çok büyüktür (60.000+ satır).
    *   **ASLA dosyanın tamamını LLM Context'ine yüklemeyin.**
    *   Kullanıcı bir hisse sorduğunda (Örn: "THYAO"), JSON içinden **sadece o hisseye ait objeyi** bulup çekin.

3.  **KAPSAM DIŞI SEKTÖRLER:**
    *   Bu modül **Banka (XBANK)** ve **Sigorta (XSGRT)** sektörlerini analiz etmez (Bilanço yapıları farklı olduğu için).
    *   Eğer kullanıcı bu sektörlerden bir hisse sorarsa (Örn: AKBNK, GARAN), JSON'da bulamayacaksınız. Bu durumda nazikçe "Bu modül banka/sigorta hisselerini kapsamamaktadır" şeklinde yanıt verin. Sistemin hata vermesini engelleyin.

---

## 🛠️ Yönetici Paneli (Veri Güncelleme)

Bu bölüm sadece **sistem yöneticisi** içindir. Finansal tablolar (KAP) açıklandığında verileri güncellemek için kullanılır.

**Otomatik Pipeline:**
```bash
run_financial_pipeline.bat
```
*   Bu script sırasıyla şu işlemleri yapar:
    1.  Veri Çekme (Kullanıcı onayı ister)
    2.  Excel -> CSV Dönüşümü
    3.  Skorlama Hesaplaması (`Finansal_Skorlar.csv` üretir)
    4.  JSON Dönüşümü (`final_financial_analysis_payload.json` üretir)

---

## 📂 Dosya Yapısı

*   `final_financial_analysis_payload.json`: **[ANA ÇIKTI]** Entegrasyon için kullanılacak tek dosya.
*   `Finansal_Skorlar.csv`: Hesaplamaların ara çıktısı (CSV formatında incelemek isteyenler için).
*   `llm_besleme_semasi.txt`: LLM'e veri gönderirken System Prompt'a eklenecek "Veri Yorumlama Rehberi".
*   `Sektor_Hisseleri_Guncel.csv`: Sektör tanımları referans dosyası.

---

## 🔗 Entegrasyon Mantığı (Kural Tabanlı / Rule-Based)

Bu modül karmaşık bir "Agent Tool" olarak değil, **deterministik bir veri sağlayıcı** olarak tasarlanmıştır.

**Akış Şöyledir:**
1.  **Girdi:** Kullanıcı sadece hisse kodunu seçer/yazar (Örn: `THYAO`).
2.  **İşlem (Backend):** Sistem, `final_financial_analysis_payload.json` dosyasında bu hisseyi arar.
3.  **Çıktı (LLM Besleme):**
    *   Eğer hisse JSON'da varsa: O hisseye ait JSON bloğu + `llm_besleme_semasi.txt` içeriği birleştirilip LLM'e gönderilir.
    *   Eğer hisse JSON'da yoksa (Banka/Sigorta veya Hatalı Kod): Kullanıcıya hazır bir şablon mesaj ile bilgi verilir (LLM'e gidilmez).

**Örnek Python Lookup:**
```python
import json

def get_stock_context(symbol):
    # 1. Veriyi Yükle (Cachelenebilir)
    with open("final_financial_analysis_payload.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # 2. Ara
    target = next((item for item in data if item["1_KIMLIK_VE_OZET"]["Hisse_Sembolu"] == symbol), None)
    
    # 3. Sonuç
    if target:
        return json.dumps(target, indent=2, ensure_ascii=False)
    else:
        return None # Veya özel hata mesajı
```

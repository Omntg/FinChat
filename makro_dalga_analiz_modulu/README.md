# Makro Dalga Analizi Modülü (Macro Waves Module) - Entegrasyon Kılavuzu

Bu modül, Türkiye piyasaları için **Makroekonomik Zemin Analizi** yapan otonom bir sistemdir.
EVDS (TCMB) ve dış kaynaklardan veri çeker, finansal modellerle (Reel Faiz, Reel Büyüme, Z-Score) işler ve **LLM (Large Language Model) tarafından yorumlanmaya hazır** yapılandırılmış bir JSON çıktısı üretir.

## 🎯 Modülün Amacı
Yatırım karar mekanizmasının "Makroekonomik Bağlam" katmanını oluşturmaktır.
*   **Girdi:** Makro Veriler (Enflasyon, M2, Faiz, CDS, Kur).
*   **İşlem:** Ekonometrik normalizasyon, gecikme cezalandırması (lag penalty), reel düzeltme.
*   **Çıktı:** Piyasaların genel yönünü (Bullish/Bearish) ve risk seviyesini gösteren sinyaller.

---

## 🚀 Hızlı Başlangıç (Quick Start)

Modülü çalıştırmak ve çıktıyı almak için tek komut yeterlidir:

```bash
# Modül klasörüne girin (Önemli: config.json göreceli yolla çalışır)
cd makro_dalga_analizi

# Ana yönetici scripti çalıştırın
python main.py
```

**Çıktı:** Klasör içinde `macro_analysis.json` dosyası oluşur/güncellenir.

---

## 📂 Bileşen Mimarisi (Component Architecture)

Bu modülü entegre edecek AI Coder, aşağıdaki dosyaların görevlerini ve bağımlılıklarını bilmelidir.

### A. Yürütülebilir Kodlar (Executables)

1.  **`main.py` (Orchestrator - Entry Point)**
    *   **Görevi:** Sistemin orkestra şefidir.
    *   **İşleyiş:** Önce `fetch_and_parse_cds.py`'yi çalıştırır, ardından `macro_waves_pipeline.py`'yi tetikler. Hata yönetimi ve loglama (`system_run.log`) yapar.
    *   **Entegrasyon Notu:** LangChain veya ana uygulamanız, sadece bu dosyayı `subprocess` olarak çağırmalıdır.

2.  **`macro_waves_pipeline.py` (Core Engine)**
    *   **Görevi:** Hesaplama motorudur. EVDS'ye bağlanır, verileri çeker, `real_yoy` (Reel Büyüme) ve `real_spread` (Reel Faiz) hesaplarını yapar, Z-Score normalizasyonu uygular.
    *   **Önemli Fonksiyon:** `generate_llm_json(results)` fonksiyonu, çıktıyı LLM formatına çevirir.

3.  **`fetch_and_parse_cds.py` (Data Fetcher)**
    *   **Görevi:** EVDS'de olmayan CDS (Risk Primi) verisini dış kaynaklardan (web scraping/manuel) günceller ve `cds_history.csv` ile `external_data.json` dosyalarına yazar.

### B. Konfigürasyon ve Veri (State & Configs)

4.  **`config.json` (Configuration)**
    *   **Görevi:** Hangi verinin çekileceğini (EVDS Kodları), frekansını (Weekly/Monthly), ağırlığını ve hesaplama yöntemini (Agg_Method) belirler.
    *   **Kullanım:** Yeni bir veri eklemek isterseniz burayı düzenleyin. Kod değişikliği gerekmez.

5.  **`external_data.json`** & **`cds_history.csv`** (Persistence)
    *   **Görevi:** Veri sürekliliğini sağlar. CDS gibi anlık çekilemeyen veriler burada tutulur. Pipeline her çalıştığında buradaki en son veriyi baz alır.

### C. LLM Entegrasyon Katmanı (Integration Layer)

6.  **`macro_analysis.json` (Output Artifact)**
    *   **Görevi:** Modülün **ÇIKTISIDIR**.
    *   **Format:** Standart JSON.
    *   **Kullanım:** Ana uygulamanız (LangChain), `main.py` çalışıp bittikten sonra bu dosyayı okumalı ve Prompt'un **USER CONTENT** kısmına eklemelidir.

7.  **`macro_llm_schema.txt` (System Prompt Context)**
    *   **Görevi:** LLM'e veriyi nasıl yorumlayacağını öğreten "Kullanma Kılavuzu"dur.
    *   **Kullanım:** Ana uygulamanız, bu dosyanın içeriğini okuyup Prompt'un **SYSTEM MESSAGE** kısmına eklemelidir.
    *   **Uyarı:** Bu dosya içindeki JSON sadece şablondur. Modelin gerçek analiz için `macro_analysis.json`'a bakması gerektiği içinde belirtilmiştir.

### D. Güvenlik (Security)

8.  **`APIKEY_FOLDER/api_key.txt`**
    *   **Görevi:** EVDS API anahtarını saklar.
    *   **Mekanizma:** Kod önce `EVDS_API_KEY` çevre değişkenine (Environment Variable) bakar. Bulamazsa bu dosyayı okur.
    *   **Tavsiye:** Docker veya Cloud ortamında çalıştırırken Environment Variable kullanın. Lokal testlerde dosya kullanabilirsiniz.

---

## 🤖 LangChain / AI Coder İçin Entegrasyon Akışı

Ana uygulamanızın (Master Agent) bu modülü kullanma sırası şöyle olmalıdır:

1.  **Tetikle:** `subprocess.run(["python", "makro_dalga_analizi/main.py"])` ile modülü çalıştır.
2.  **Bekle:** İşlem bitene kadar bekle (Exit Code 0 kontrolü yap).
3.  **Oku (Context):** `makro_dalga_analizi/macro_llm_schema.txt` dosyasını oku -> **System Prompt'a ekle.**
4.  **Oku (Data):** `makro_dalga_analizi/macro_analysis.json` dosyasını oku -> **User Prompt'a ekle.**
5.  **Sorgula:** LLM'e "Bu makro verilere göre piyasa yönü nedir?" diye sor.

### Örnek Prompt Yapısı

```text
--- SYSTEM ---
[macro_llm_schema.txt İçeriği]

--- USER ---
GÜNCEL MAKRO VERİLER (LIVE DATA):
[macro_analysis.json İçeriği]

GÖREV:
Yukarıdaki güncel verileri analiz et ve hisse senedi piyasası için risk/fırsat durumunu raporla.
```

# FinChat

**BIST hisseleri için makro, teknik ve temel analiz raporu**

FinChat, girilen hisse kodu için üç analiz alanını bir araya getiren bir araştırma prototipidir. Python betikleri piyasa ve finansal verileri yapılandırılmış dosyalara dönüştürür. FastAPI bu dosyalardan ilgili verileri alır, LangChain ile analiz metinlerini üretir ve üç sonucu ortak bir raporda birleştirir.

[Çalışma ekranı](#çalışma-ekranı) · [Mimari](#mimari) · [Yerel çalıştırma](#yerel-çalıştırma)

## Çalışma ekranı

Aşağıdaki tam sayfa görüntüde, depoda kayıtlı [Aralık 2025 tarihli THYAO yanıtı](api_response.json) FinChat arayüzünde açılmıştır. Üstte üç analiz kartı, altta bu analizleri birleştiren sentez raporu görünür.

[![FinChat çalışma ekranı. THYAO için makro, teknik ve temel analiz kartları ile sentez raporu.](docs/finchat-uygulama.jpg)](docs/finchat-analiz-raporu.jpg)

[Tüm kartların açık olduğu tam boy rapor](docs/finchat-analiz-raporu.jpg)

### ISKPL analiz çıktısı

Proje sunumundan alınan FinChat ekranı.

[![ISKPL analiz raporunda makro, teknik ve temel analiz kartları](docs/finchat-iskpl-analiz.png)](docs/finchat-iskpl-analiz.png)

## Mimari

Analiz verileri, kullanıcı isteğinden önce ayrı betiklerle hazırlanır. FastAPI, istek sırasında yapılandırılmış çıktıları okur. LangChain üç analiz görevini başlatır ve dönen metinlerden sentez raporu üretir. Next.js sonuçları üç kart ve bir ortak rapor olarak gösterir.

```mermaid
%%{init: {"flowchart": {"curve": "linear", "nodeSpacing": 24, "rankSpacing": 32}}}%%
flowchart LR
    modules["Makro · Teknik · Temel"] --> data[("JSON çıktıları")]
    data --> api["FastAPI"]
    web["Next.js"] -->|"Hisse kodu"| api
    api --> chains["LangChain · üç analiz ve sentez"]
    chains --> api
    api -->|"Rapor"| web
```

| Veri modülü | Hazırladığı içerik |
| :--- | :--- |
| [Makro dalga analizi](makro_dalga_analiz_modulu/) | Likidite, CDS, faiz, enflasyon, kur baskısı ve fon akışı gibi piyasa göstergeleri |
| [Teknik analiz](teknik_analiz_modulu/) | EMA trendi, momentum, regresyon, likidite, alfa riski ve destek/direnç verileri |
| [Temel analiz](temel_analiz_modulu/) | Şirket finansallarından büyüme, kârlılık, nakit akışı ve borçluluk göstergeleri ile Piotroski, Altman ve Beneish skorları |

### İş akışı ne zaman çalışır?

| Aşama | Ne zaman çalışır? | Çıktı |
| :--- | :--- | :--- |
| Veri hazırlama | Piyasa veya finansal veriler güncellendiğinde ilgili analiz betiği çalıştırılır. | Makro, teknik ve temel analiz için ayrı JSON dosyaları |
| Hisse sorgusu | Kullanıcı hisse kodunu gönderdiğinde FastAPI ilgili dosyaları okur. | Makro bağlam ile hisseye özel teknik ve temel analiz |
| Sentez | İstek içindeki model görevleri tamamlandığında çalışır. | Üç metni birleştiren rapor ve modül bazında veri durumu |

**API.** `POST /api/v1/chat` bir sorgu alır. Yanıtta sembol, üç analiz metni, sentez ve her modül için veri bulunup bulunmadığı bilgisi yer alır. `GET /health` servis durumunu döndürür.

**Teknolojiler.** Python, FastAPI, LangChain ve OpenAI uyumlu model API’si. Arayüzde Next.js, TypeScript, React ve Tailwind CSS kullanılır.

## Yerel çalıştırma

Depodaki JSON çıktıları yerel başlangıç için kullanılabilir. Yeni rapor üretimi, yapılandırılan model sağlayıcısı için bir API anahtarı gerektirir.

### API

Repo kökünde bir Python sanal ortamı oluşturup etkinleştirdikten sonra bağımlılıkları yükleyin.

```bash
python -m pip install -r backend/requirements.txt
```

`backend/.env` içinde `LLM_API_KEY` tanımlayın. Model sağlayıcısına göre `LLM_BASE_URL` ve `LLM_MODEL` değerleri de ayarlanabilir. Ardından API’yi başlatın.

```bash
cd backend
python run_server.py
```

### Web arayüzü

Ayrı bir terminalde repo kökünden çalıştırın.

```bash
cd frontend
npm ci
npm run dev
```

Next.js’in gösterdiği yerel adresi tarayıcıda açın. Web arayüzü API’ye `http://127.0.0.1:8000` üzerinden bağlanır.

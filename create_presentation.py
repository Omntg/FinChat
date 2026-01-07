"""
FinChat Proje Sunumu - PPTX Oluşturucu
Profesyonel Yazılım Geliştirme 2 Dersi
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# Presentation oluştur
prs = Presentation()
prs.slide_width = Inches(13.333)  # 16:9 format
prs.slide_height = Inches(7.5)

# Renk paleti
DARK_BG = RGBColor(15, 23, 42)  # Koyu lacivert
PRIMARY = RGBColor(59, 130, 246)  # Mavi
ACCENT = RGBColor(16, 185, 129)  # Yeşil
TEXT_WHITE = RGBColor(255, 255, 255)
TEXT_GRAY = RGBColor(148, 163, 184)

def add_title_slide(title, subtitle=""):
    slide_layout = prs.slide_layouts[6]  # Blank
    slide = prs.slides.add_slide(slide_layout)
    
    # Background
    background = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    background.fill.solid()
    background.fill.fore_color.rgb = DARK_BG
    background.line.fill.background()
    
    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.5), Inches(12.333), Inches(1.5))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE
    p.alignment = PP_ALIGN.CENTER
    
    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(24)
        p2.font.color.rgb = TEXT_GRAY
        p2.alignment = PP_ALIGN.CENTER
    
    return slide

def add_content_slide(title, bullets, subtitle=""):
    slide_layout = prs.slide_layouts[6]  # Blank
    slide = prs.slides.add_slide(slide_layout)
    
    # Background
    background = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    background.fill.solid()
    background.fill.fore_color.rgb = DARK_BG
    background.line.fill.background()
    
    # Title bar
    title_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.2))
    title_bar.fill.solid()
    title_bar.fill.fore_color.rgb = RGBColor(30, 41, 59)
    title_bar.line.fill.background()
    
    # Title text
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12), Inches(0.7))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE
    
    # Subtitle if exists
    start_y = Inches(1.5)
    if subtitle:
        sub_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.4), Inches(12), Inches(0.5))
        tf = sub_box.text_frame
        p = tf.paragraphs[0]
        p.text = subtitle
        p.font.size = Pt(18)
        p.font.italic = True
        p.font.color.rgb = PRIMARY
        start_y = Inches(2)
    
    # Bullets
    bullet_box = slide.shapes.add_textbox(Inches(0.7), start_y, Inches(12), Inches(5))
    tf = bullet_box.text_frame
    tf.word_wrap = True
    
    for i, bullet in enumerate(bullets):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        
        # Check for sub-bullet
        if bullet.startswith("  "):
            p.text = "    • " + bullet.strip()
            p.font.size = Pt(18)
            p.font.color.rgb = TEXT_GRAY
        else:
            p.text = "▸ " + bullet
            p.font.size = Pt(22)
            p.font.color.rgb = TEXT_WHITE
        
        p.space_after = Pt(12)
    
    return slide

def add_two_column_slide(title, left_title, left_items, right_title, right_items):
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    
    # Background
    background = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    background.fill.solid()
    background.fill.fore_color.rgb = DARK_BG
    background.line.fill.background()
    
    # Title bar
    title_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.2))
    title_bar.fill.solid()
    title_bar.fill.fore_color.rgb = RGBColor(30, 41, 59)
    title_bar.line.fill.background()
    
    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12), Inches(0.7))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE
    
    # Left column title
    left_title_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.4), Inches(6), Inches(0.5))
    tf = left_title_box.text_frame
    p = tf.paragraphs[0]
    p.text = left_title
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = PRIMARY
    
    # Left column content
    left_box = slide.shapes.add_textbox(Inches(0.5), Inches(2), Inches(5.8), Inches(5))
    tf = left_box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(left_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = "• " + item
        p.font.size = Pt(18)
        p.font.color.rgb = TEXT_WHITE
        p.space_after = Pt(8)
    
    # Right column title
    right_title_box = slide.shapes.add_textbox(Inches(6.8), Inches(1.4), Inches(6), Inches(0.5))
    tf = right_title_box.text_frame
    p = tf.paragraphs[0]
    p.text = right_title
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = ACCENT
    
    # Right column content
    right_box = slide.shapes.add_textbox(Inches(6.8), Inches(2), Inches(5.8), Inches(5))
    tf = right_box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(right_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = "• " + item
        p.font.size = Pt(18)
        p.font.color.rgb = TEXT_WHITE
        p.space_after = Pt(8)
    
    return slide

# ============================================================================
# SLAYTLAR
# ============================================================================

# SLAYT 1: Kapak
add_title_slide(
    "FinChat",
    "Yapay Zeka Destekli Finansal Analiz Platformu\n\nProfesyonel Yazılım Geliştirme 2 - Proje Sunumu\nOcak 2026"
)

# SLAYT 2: İçindekiler
add_content_slide(
    "İçindekiler",
    [
        "Projenin Amacı ve Kapsamı",
        "Kullanılan Teknolojiler",
        "Sistem Tasarımı ve Mimari",
        "Veri Toplama ve İşleme Süreçleri",
        "Kodlama ve Geliştirme Süreci",
        "Arayüz Tasarımı",
        "Karşılaşılan Sorunlar ve Çözümler",
        "Sonuçlar ve Değerlendirme"
    ]
)

# SLAYT 3: Projenin Amacı
add_content_slide(
    "1. Projenin Amacı",
    [
        "BIST hisseleri için yapay zeka destekli kapsamlı finansal analiz",
        "3 farklı analiz perspektifini tek platformda birleştirme:",
        "  Makroekonomik Analiz (Piyasa zemini)",
        "  Teknik Analiz (Fiyat ve hacim)",
        "  Temel Analiz (Finansal tablolar)",
        "LLM teknolojisi ile verileri anlamlı yorumlara dönüştürme",
        "Profesyonel fon yöneticisi kalitesinde analiz sunma"
    ],
    subtitle="Yatırımcılar için kapsamlı analiz platformu"
)

# SLAYT 4: Kapsam ve Çıktılar
add_content_slide(
    "1. Kapsam ve Beklenen Çıktılar",
    [
        "Backend: FastAPI + LangChain Map-Reduce Pipeline",
        "Frontend: Next.js 14 + React 19 + Tailwind CSS",
        "3 Ayrı Veri Analiz Modülü (Python)",
        "Beklenen Çıktılar:",
        "  Hisse sembolü ile kapsamlı analiz",
        "  AL/SAT/TUT önerileri",
        "  Risk seviyeleri ve destek/direnç noktaları",
        "  Markdown formatında okunabilir raporlar"
    ]
)

# SLAYT 5: Kullanılan Teknolojiler
add_two_column_slide(
    "2. Kullanılan Teknolojiler",
    "Backend",
    [
        "Python 3.10+",
        "FastAPI (REST API)",
        "LangChain (LLM Orkestrasyonu)",
        "Pydantic 2.0+ (Veri Doğrulama)",
        "asyncio (Asenkron İşlem)",
        "ZhipuAI GLM-4.5-Flash (LLM)"
    ],
    "Frontend",
    [
        "Next.js 16 (App Router)",
        "React 19",
        "TypeScript 5",
        "Tailwind CSS 4",
        "Framer Motion (Animasyon)",
        "react-markdown"
    ]
)

# SLAYT 6: Sistem Mimarisi
add_content_slide(
    "3. Sistem Tasarımı ve Mimari",
    [
        "Modüler Mimari: Frontend → Backend → 3 Veri Modülü → LLM",
        "Repository Pattern ile veritabanı bağımsızlığı",
        "Map-Reduce Pipeline:",
        "  MAP: 3 paralel LLM zinciri (Makro, Teknik, Temel)",
        "  REDUCE: Sentez zinciri (Senior CIO rolü)",
        "Sembol Çıkarma: Regex tabanlı (LLM kullanılmaz)",
        "Eşzamanlılık: asyncio.Semaphore(2) ile sınırlı"
    ],
    subtitle="FastAPI + LangChain + Next.js"
)

# SLAYT 7: Repository Pattern
add_content_slide(
    "3. Repository Pattern",
    [
        "Soyut temel sınıf: BaseStockRepository",
        "JSON implementasyonu: JsonFileStockRepository",
        "Servis katmanı veri kaynağından bağımsız",
        "Gelecekte Supabase migrasyonuna hazır",
        "Metodlar:",
        "  get_macro_data() / get_macro_schema()",
        "  get_technical_data(symbol) / get_technical_schema()",
        "  get_fundamental_data(symbol) / get_fundamental_schema()"
    ],
    subtitle="Genişletilebilir veri erişim katmanı"
)

# SLAYT 8: Veri Modülleri
add_content_slide(
    "4. Veri Toplama ve İşleme",
    [
        "Makro Dalga Modülü:",
        "  EVDS (TCMB) + CDS verileri → Reel faiz, büyüme, Z-Score",
        "Teknik Analiz Modülü:",
        "  TradingView → EMA, Momentum, Regresyon, Likidite, S/R, Alpha",
        "Temel Analiz Modülü:",
        "  KAP Bilançoları → ROE, ROIC, Piotroski, Altman-Z, Beneish-M",
        "Her modül JSON çıktısı + LLM şeması üretir",
        "Periyodik güncelleme (günlük/çeyreklik)"
    ],
    subtitle="3 bağımsız veri pipeline"
)

# SLAYT 9: Backend Geliştirme
add_content_slide(
    "5. Kodlama Süreci - Backend",
    [
        "Pydantic modelleri: ChatRequest, ChatResponse",
        "Repository: JsonFileStockRepository (UTF-8, lazy loading)",
        "LLM Servisi: AnalysisService sınıfı",
        "  4 LangChain zinciri (Makro, Teknik, Temel, Sentez)",
        "  Paralel işlem: asyncio.gather()",
        "API: /api/v1/chat (POST), /health (GET)",
        "CORS: Tüm originler izinli (geliştirme)"
    ]
)

# SLAYT 10: Frontend Geliştirme
add_content_slide(
    "5. Kodlama Süreci - Frontend",
    [
        "Next.js 14 App Router + TypeScript",
        "Bileşenler:",
        "  SearchHero: Arama formu (glassmorphism efekti)",
        "  AnalysisCard: 3 sütunlu analiz kartları",
        "  TypingLoader: Yazı makinesi animasyonu",
        "Ana Sayfa: 3+1 grid layout (Makro/Teknik/Temel + Sentez)",
        "Dark mode, premium tasarım, react-markdown render"
    ]
)

# SLAYT 11: Arayüz Tasarımı
add_content_slide(
    "6. Arayüz Tasarımı",
    [
        "Dark Mode: Koyu lacivert arka plan",
        "Glassmorphism: Yarı saydam kartlar, backdrop-blur",
        "Renk Paleti:",
        "  Makro: Mavi, Teknik: Yeşil, Temel: Mor, Sentez: Amber",
        "Typography: Inter font ailesi",
        "Responsive: Mobile-first, md breakpoint'te 3 sütun",
        "Markdown destekli içerik gösterimi"
    ],
    subtitle="Premium ve modern kullanıcı deneyimi"
)

# SLAYT 12: Karşılaşılan Sorunlar
add_two_column_slide(
    "7. Karşılaşılan Sorunlar ve Çözümler",
    "Sorunlar",
    [
        "ZhipuAI 429 hatası",
        "2MB+ JSON dosyaları",
        "Türkçe karakter encoding",
        "Banka/Sigorta eksik veri",
        "Yavaş API yanıtları (30s+)"
    ],
    "Çözümler",
    [
        "Semaphore(2) ile limit",
        "Lazy loading + cache",
        "UTF-8 + ensure_ascii=False",
        "Graceful skip (None check)",
        "Paralel LLM çağrıları (10-15s)"
    ]
)

# SLAYT 13: Başarılar
add_content_slide(
    "8. Sonuçlar - Başarılar",
    [
        "✅ Modüler ve genişletilebilir mimari",
        "✅ Repository Pattern ile DB bağımsızlığı",
        "✅ Paralel LLM işleme (Map-Reduce)",
        "✅ Premium ve modern kullanıcı arayüzü",
        "✅ 3 farklı analiz perspektifi entegrasyonu",
        "✅ Türkçe dil desteği",
        "✅ Hata toleranslı sistem"
    ]
)

# SLAYT 14: Gelecek Geliştirmeler
add_content_slide(
    "8. Sonuçlar - Gelecek Geliştirmeler",
    [
        "Supabase veritabanı migrasyonu",
        "Kullanıcı yetkilendirme sistemi",
        "Portföy takibi ve alarm sistemi",
        "Redis cache ve streaming LLM yanıtları",
        "WebSocket desteği",
        "React Native mobil uygulama"
    ]
)

# SLAYT 15: Kapanış
add_title_slide(
    "Teşekkürler",
    "Sorular?\n\nFinChat - Yapay Zeka Destekli Finansal Analiz Platformu"
)

# Kaydet
output_path = "FinChat_Sunum_Profesyonel_Yazilim_Gelistirme_2.pptx"
prs.save(output_path)
print(f"✅ Sunum oluşturuldu: {output_path}")
print(f"📊 Toplam slayt sayısı: {len(prs.slides)}")

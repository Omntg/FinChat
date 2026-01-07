@echo off
chcp 65001 > nul
echo ========================================================
echo   LLM TEKNIK ANALIZ VERI BORU HATTI (PIPELINE)
echo ========================================================
echo.

:: 1. Veri Cekme
echo [1/6] Piyasa Verileri Cekiliyor (tvData_4s_1D.py)...
python tvData_4s_1D.py
if %errorlevel% neq 0 (
    echo [UYARI] Veri cekme adiminda hata oldu veya oturum acilamadi.
    echo Mevcut CSV dosyalari ile devam ediliyor...
) else (
    echo [OK] Veriler guncellendi.
)
echo.

:: 2. EMA Skorlama
echo [2/6] Trend ve EMA Skorlari Hesaplaniyor (calculate_ema_score.py)...
python calculate_ema_score.py
if %errorlevel% neq 0 goto :error
echo.

:: 3. Momentum Skorlama
echo [3/6] Momentum ve Ivme Analizi (calculate_momentum_score.py)...
python calculate_momentum_score.py
if %errorlevel% neq 0 goto :error
echo.

:: 4. Regresyon Skorlama
echo [4/6] Regresyon Kanal Analizi (calculate_reg_score.py)...
python calculate_reg_score.py
if %errorlevel% neq 0 goto :error
echo.

:: 5. Likidite Skorlama
echo [5/7] Likidite ve Guven Analizi (calculate_liquidity_score.py)...
python calculate_liquidity_score.py
if %errorlevel% neq 0 goto :error
echo.

:: 6. Risk ve Alpha (Yeni)
echo [6/7] Risk ve Alpha Analizi (calculate_alpha_risk.py)...
python calculate_alpha_risk.py
if %errorlevel% neq 0 goto :error
echo.

:: 7. Destek/Direnc (S/R)
echo [7/7] Destek ve Direnc Seviyeleri (SR.py)...
python SR.py
if %errorlevel% neq 0 goto :error
echo.

:: 8. Birlestirme (Master JSON)
echo [SON] Tum Veriler Birlestiriliyor (generate_master_json.py)...
python generate_master_json.py
if %errorlevel% neq 0 goto :error
echo.

echo ========================================================
echo [BASARILI] Pipeline tamamlandi. 
echo Cikti Dosyasi: final_analysis_payload.json
echo ========================================================
pause
exit /b 0

:error
echo.
echo [HATA] Bir adimda kritik hata olustu. Islem durduruldu.
pause
exit /b 1

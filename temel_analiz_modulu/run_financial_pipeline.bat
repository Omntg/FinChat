@echo off
chcp 65001 > nul
echo ========================================================
echo   TEMEL FINANSAL ANALIZ BORU HATTI (YONETICI MODU)
echo ========================================================
echo.
echo [DIKKAT] Bu script tum finansal veri setini internetten ceker ve yeniler.
echo Veri cekme islemi 10-15 dakika surebilir.
echo.
set /p onay="Verileri guncellemek istiyor musunuz? (E/H): "
if /i "%onay%" neq "E" goto :skip_data

:: 1. Veri Cekme
echo.
echo [1/4] Finansal Tablolar Cekiliyor (Finansal_Veri.py)...
python Finansal_Veri.py
if %errorlevel% neq 0 goto :error
echo [OK] Veriler indirildi.
echo.

:skip_data
:: 2. Excel -> CSV Donusumu
echo [2/4] Excel Verileri CSV Formatina Donusturuluyor...
python convert_excel_to_csv.py
if %errorlevel% neq 0 goto :error
echo.

:: 3. Skorlama Motoru
echo [3/4] Finansal Skorlama ve Puanlama Yapiliyor...
python scoring_fa.py
if %errorlevel% neq 0 goto :error
echo.

:: 4. JSON Uretimi
echo [4/4] LLM Icin Master JSON Olusturuluyor...
python generate_financial_master_json.py
if %errorlevel% neq 0 goto :error
echo.

echo ========================================================
echo [BASARILI] Finansal Analiz Tamamlandi.
echo Ana Cikti: final_financial_analysis_payload.json
echo Kaynak: Finansal_Skorlar.csv
echo ========================================================
pause
exit /b 0

:error
echo.
echo [HATA] Bir adimda hata olustu. Islem durduruldu.
pause
exit /b 1
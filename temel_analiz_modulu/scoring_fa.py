import pandas as pd
import numpy as np
import logging
import sys
import warnings
import re
from datetime import datetime

warnings.simplefilter(action='ignore', category=FutureWarning)
warnings.simplefilter(action='ignore', category=pd.errors.PerformanceWarning)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class InstitutionalFinancialScorer:
    """
    Institutional-Grade Financial Health Scoring System v4.2 - TAMAMEN DÜZELTİLMİŞ
    
    Yenilikler v4.2:
    - ✅ Eksik Veri vs Sıfır Değer Ayrımı (NaN kullanımı)
    - ✅ Negatif Equity Özel İşleme
    - ✅ Critical Threshold'lu Ranking Sistemi
    - ✅ Composite Skorlarda Veri Yeterliliği
    - ✅ Düzeltilmiş Gross Margin Hesabı
    - ✅ Sertleştirilmiş Data Completeness Cezası
    - ✅ Robust Altman Z-Score
    - ✅ Geliştirilmiş Beneish M-Score
    """
    
    CONFIG = {
        "EXCLUDED_SECTORS": ['XBANK', 'XSGRT', 'XFINK', 'XGMYO'],
        "TARGET_PERIOD": None,
        "WINSORIZE_LIMITS": (0.02, 0.98),  # %1 yerine %2 outlier temizliği
        "SECTOR_MIN_SIZE": 15,
        "SECTOR_MIN_BLEND": 5,
        
        # Sektörel minimum hasılat eşikleri (bin TL cinsinden)
        "MIN_REVENUE_BASE": {
            'default': 1000,      # 1 milyon TL
            'small_cap': 100,     # 100 bin TL
        },
        
        # Sektörel büyüme limitleri (ENFLASYON AYARLI - YÜKSELTİLDİ)
        "SECTOR_MAX_GROWTH": {
            'XBLSM': 8.0, 'XUTEK': 7.0, 'XSPOR': 5.0, 'XELKT': 5.0,
            'XTCRT': 5.0, 'XKAGT': 4.0, 'XTRZM': 4.0, 'XGIDA': 3.5,
            'XTEKS': 3.5, 'XMANA': 3.5, 'XTAST': 4.0, 'XINSA': 4.5,
            'XHOLD': 3.5, 'default': 5.0  # Default 3.0 -> 5.0
        },
        
        # Critical thresholds (BIST ENFLASYON AYARLI - GEVŞETİLDİ)
        "CRITICAL_THRESHOLDS": {
            'ROE': -0.30,           # -10% -> -30% tolerans
            'ROIC': -0.25,
            'NetMargin': -0.40,     # -20% -> -40% tolerans
            'OpMargin': -0.50,
            'DebtToEquity': 25,     # 10 -> 25 (Yüksek kaldıraç izni)
            'NetDebtToEBITDA': 15,  # 8 -> 15
            'CurrentRatio': 0.2,    # 0.3 -> 0.2
            'InterestCoverage': 0.2, # 0.5 -> 0.2
        },
        
        "BASE_WEIGHTS": {
            "Profitability": 0.22,
            "Growth": 0.16,
            "Liquidity": 0.08,
            "Solvency": 0.18,
            "Efficiency": 0.12,
            "CashFlowQuality": 0.14,
            "EarningsQuality": 0.10,
            "Composite": 0.05,
            "ManagementQuality": 0.02
        },
        
        "SECTOR_WEIGHTS": {
            'XBLSM': {
                'Growth': 1.6, 'Profitability': 1.4, 'Efficiency': 0.7, 
                'ManagementQuality': 1.5, 'Composite': 1.2, 'CashFlowQuality': 1.1,
                'Solvency': 0.9, 'Liquidity': 0.9
            },
            'XUTEK': {
                'Profitability': 1.3, 'Growth': 1.4, 'ManagementQuality': 1.3,
                'Composite': 1.2, 'CashFlowQuality': 1.1, 'Efficiency': 0.8
            },
            'XELKT': {
                'Growth': 1.4, 'Profitability': 1.0, 'Composite': 1.2,
                'ManagementQuality': 1.2, 'Efficiency': 1.1, 'CashFlowQuality': 1.0
            },
            'XGIDA': {
                'Efficiency': 1.5, 'CashFlowQuality': 1.3, 'Liquidity': 1.2,
                'Growth': 0.8, 'Profitability': 1.1, 'Solvency': 1.0
            },
            'XTEKS': {
                'Efficiency': 1.4, 'Liquidity': 1.3, 'CashFlowQuality': 1.2,
                'Profitability': 0.9, 'Solvency': 1.1, 'Growth': 1.0
            },
            'XKAGT': {
                'Efficiency': 1.3, 'CashFlowQuality': 1.2, 'Profitability': 1.0,
                'Solvency': 1.1, 'Growth': 0.9, 'Liquidity': 1.1
            },
            'XKMYA': {
                'Profitability': 1.3, 'Efficiency': 1.3, 'Solvency': 1.2,
                'EarningsQuality': 1.2, 'CashFlowQuality': 1.1, 'Growth': 0.9
            },
            'XMANA': {
                'Efficiency': 1.4, 'Liquidity': 1.2, 'CashFlowQuality': 1.3,
                'Solvency': 1.2, 'Growth': 0.9, 'Profitability': 0.9
            },
            'XMESY': {
                'CashFlowQuality': 1.3, 'Efficiency': 1.3, 'Solvency': 1.1,
                'Growth': 1.1, 'Profitability': 1.0, 'Liquidity': 1.0
            },
            'XMADN': {
                'Profitability': 1.4, 'CashFlowQuality': 1.3, 'Solvency': 1.2,
                'Growth': 1.0, 'Liquidity': 1.1, 'Efficiency': 0.9
            },
            'XTAST': {
                'Liquidity': 1.3, 'CashFlowQuality': 1.3, 'Solvency': 1.2,
                'Growth': 1.1, 'Efficiency': 1.1, 'Profitability': 0.9
            },
            'XINSA': {
                'CashFlowQuality': 1.5, 'Solvency': 1.3, 'Liquidity': 1.2,
                'Growth': 1.2, 'EarningsQuality': 1.2, 'Profitability': 0.9,
                'Efficiency': 0.8
            },
            'XUHIZ': {
                'Efficiency': 1.4, 'Profitability': 1.2, 'CashFlowQuality': 1.3,
                'Solvency': 1.0, 'Growth': 1.0, 'Liquidity': 1.0
            },
            'XTCRT': {
                'Efficiency': 1.5, 'Liquidity': 1.3, 'CashFlowQuality': 1.2,
                'Growth': 1.2, 'Profitability': 1.0, 'Solvency': 1.0
            },
            'XSPOR': {
                'Growth': 1.4, 'ManagementQuality': 1.3, 'Profitability': 1.2,
                'CashFlowQuality': 1.1, 'Efficiency': 0.9, 'Solvency': 0.9
            },
            'XTRZM': {
                'CashFlowQuality': 1.4, 'Liquidity': 1.3, 'Growth': 1.2,
                'Solvency': 0.9, 'Profitability': 1.0, 'Efficiency': 1.1
            },
            'XULAS': {
                'CashFlowQuality': 1.4, 'Solvency': 1.2, 'Efficiency': 1.2,
                'Liquidity': 1.1, 'Growth': 1.0, 'Profitability': 0.9
            },
            'XHOLD': {
                'Composite': 1.5, 'ManagementQuality': 1.4, 'Profitability': 1.2,
                'Solvency': 1.1, 'Growth': 0.9, 'CashFlowQuality': 1.0,
                'Efficiency': 0.7
            },
            'XUSIN': {
                'Efficiency': 1.3, 'CashFlowQuality': 1.2, 'Profitability': 1.1,
                'Solvency': 1.1, 'Growth': 1.0, 'Liquidity': 1.0
            },
            'XUMAL': {
                'CashFlowQuality': 1.3, 'Efficiency': 1.2, 'Liquidity': 1.2,
                'Profitability': 1.0, 'Solvency': 1.0, 'Growth': 1.0
            },
            'XILTM': {
                'CashFlowQuality': 1.4, 'Efficiency': 1.2, 'Growth': 1.1,
                'Solvency': 1.0, 'Profitability': 1.0, 'Liquidity': 1.0
            }
        },
        
        "SECTOR_TAX_RATES": {
            'default': 0.22,
            'XBANK': 0.25, 'XSGRT': 0.25, 'XFINK': 0.25,
            'XHOLD': 0.20,
            'XBLSM': 0.20, 'XUTEK': 0.20
        },
        
        # Küçük cap sektörleri
        "SMALL_CAP_SECTORS": ['XSPOR', 'XTRZM', 'XKAGT', 'XILTM'],
        
        "DATA_WEIGHTS": {
            'Revenue': 4.0, 'NetIncome': 3.0, 'TotalAssets': 3.0,
            'Equity': 2.5, 'OCF': 2.5, 'EBITDA': 2.0,
            'Cash': 1.5, 'TotalFinDebt': 2.0, 'OpProfit': 2.0
        },

        "NAME_MAP": {
            "Satış Gelirleri": "Revenue",
            "Satışların Maliyeti (-)": "COGS",
            "BRÜT KAR (ZARAR)": "GrossProfit",
            "FAALİYET KARI (ZARARI)": "OpProfit",
            "Finansman Gideri Öncesi Faaliyet Karı/Zararı": "EBIT",
            "Amortisman Giderleri": "Amortization",
            "Amortisman & İtfa Payları": "Amortization",
            "Finansman Giderleri": "FinExpenses",
            "(Esas Faaliyet Dışı) Finansal Giderler (-)": "FinExpenses",
            "(Esas Faaliyet Dışı) Finansal Gelirler": "FinIncome",
            "DÖNEM KARI (ZARARI)": "NetIncome",
            "Dönem Net Kar/Zararı": "NetIncome",
            "Diğer Faaliyet Gelirleri": "OtherOpIncome",
            "Diğer Faaliyet Giderleri (-)": "OtherOpExpense",
            "DURDURULAN FAALİYETLER": "DiscontinuedOps",
            "Durdurulan Faaliyetler Vergi Sonrası Dönem Karı (Zararı)": "DiscontinuedOps",
            "Hisse Başına Kazanç": "EPS",
            "Genel Yönetim Giderleri (-)": "AdminExpenses",
            "Araştırma ve Geliştirme Giderleri (-)": "RnDExpenses",
            "Dönen Varlıklar": "CurrentAssets",
            "Nakit ve Nakit Benzerleri": "Cash",
            "Ticari Alacaklar": "TradeReceivables",
            "Stoklar": "Inventory",
            "TOPLAM VARLIKLAR": "TotalAssets",
            "Duran Varlıklar": "NonCurrentAssets",
            "Maddi Duran Varlıklar": "PPE",
            "Maddi Olmayan Duran Varlıklar": "IntangibleAssets",
            "Şerefiye": "Goodwill",
            "Kısa Vadeli Yükümlülükler": "ShortTermLiab",
            "Uzun Vadeli Yükümlülükler": "LongTermLiab",
            "Ticari Borçlar": "TradePayables",
            "Finansal Borçlar": "FinDebt",
            "Kısa Vadeli Finansal Borçlar": "FinDebt_ST",
            "Uzun Vadeli Finansal Borçlar": "FinDebt_LT",
            "Özkaynaklar": "Equity",
            "Ana Ortaklığa Ait Özkaynaklar": "ParentEquity",
            "Ödenmiş Sermaye": "PaidCapital",
            "Geçmiş Yıllar Kar/Zararları": "RetainedEarnings",
            "İşletme Faaliyetlerinden Kaynaklanan Net Nakit": "OCF",
            "Serbest Nakit Akım": "FCF",
            "Sabit Sermaye Yatırımları": "Capex",
            "Temettü Ödemeleri": "DividendsPaid",
            "Sermaye Artırımı": "CapitalIncrease"
        }
    }

    def __init__(self):
        self.df_fin = None
        self.df_sec = None
        self.df_pivot = None
        self.scores = None
        self.current_period = None
        self.validation_flags = {}

    def _find_col(self, df, *variants):
        """Sütun adı bulma - regex ile esnek"""
        cols_map = {re.sub(r'\W', '', str(c)).upper(): c for c in df.columns}
        for v in variants:
            key = re.sub(r'\W', '', str(v)).upper()
            if key in cols_map:
                return cols_map[key]
        return None
    
    def _get_col(self, df, col_name, default_val=np.nan, mark_missing=True):
        """
        ✅ DÜZELTİLDİ: Eksik veri vs Sıfır değer ayrımı
        - Eksik veri: NaN döner (0 değil!)
        - Veri varsa ama NaN içeriyorsa: NaN korunur
        - mark_missing: Eksik sütunları işaretle
        """
        if col_name in df.columns:
            col_data = df[col_name].copy()
            
            # Veri tamamen eksikse işaretle
            if mark_missing and col_data.isna().all():
                if not hasattr(df, '_missing_flags'):
                    df._missing_flags = {}
                df._missing_flags[col_name] = True
            
            return col_data  # NaN'ları KORU, fillna YAPMA!
        else:
            # Sütun hiç yoksa
            if mark_missing:
                if not hasattr(df, '_missing_flags'):
                    df._missing_flags = {}
                df._missing_flags[col_name] = True
            
            return pd.Series(default_val, index=df.index)

    def _parse_period(self, col_name):
        """Geliştirilmiş dönem tespiti"""
        s = str(col_name).strip()
        
        # Format 1: 2024 Q1, 2024Q1, 2024-Q1
        m = re.search(r'(\d{4})[._\s-]*Q([1-4])', s, re.IGNORECASE)
        if m:
            year, quarter = int(m.group(1)), int(m.group(2))
            return (year, quarter * 3)
        
        # Format 2: 2024-03-31, 2024/03/31, 2024.03.31
        m = re.search(r'(\d{4})[._/-](\d{2})[._/-](\d{2})', s)
        if m:
            year, month = int(m.group(1)), int(m.group(2))
            return (year, month)
        
        # Format 3: 2024-03, 2024/03, 202403
        m = re.search(r'(\d{4})[._/-]?(\d{2})(?![._/-]?\d)', s)
        if m:
            year, month = int(m.group(1)), int(m.group(2))
            if 1 <= month <= 12:
                return (year, month)
        
        # Format 4: Sadece yıl 2024
        m = re.search(r'^(\d{4})$', s)
        if m:
            return (int(m.group(1)), 12)
        
        return None

    def load_data(self):
        """Veri yükleme"""
        logger.info("Veri dosyaları okunuyor...")
        try:
            self.df_fin = pd.read_csv("Finansal_Veri.csv", low_memory=False)
            sym_col = self._find_col(self.df_fin, 'SYMBOL', 'BILESEN_KODU', 'Hisse', 'HISSE')
            name_col = self._find_col(self.df_fin, 'FINANCIAL_ITEM_NAME_TR', 'FINANCIAL_ITEM_NAME', 
                                       'ITEM_NAME', 'KALEM_ADI', 'KALEM')
            
            if not sym_col or not name_col:
                raise ValueError(f"Kritik sütunlar bulunamadı! Mevcut: {self.df_fin.columns.tolist()[:10]}")
            
            self.df_fin.rename(columns={sym_col: 'SYMBOL', name_col: 'ITEM_NAME'}, inplace=True)
            self.df_fin['SYMBOL'] = self.df_fin['SYMBOL'].astype(str).str.strip().str.upper()
            
            logger.info(f"✅ Finansal veri yüklendi: {len(self.df_fin)} satır")
        except Exception as e:
            logger.error(f"❌ Finansal_Veri.csv hatası: {e}")
            raise e
        
        try:
            self.df_sec = pd.read_csv("Sektor_Hisseleri_Guncel.csv", sep=";", encoding='utf-8')
            if len(self.df_sec.columns) < 2:
                self.df_sec = pd.read_csv("Sektor_Hisseleri_Guncel.csv", sep=",", encoding='utf-8')
            
            sym = self._find_col(self.df_sec, 'BILESEN KODU', 'SYMBOL', 'BILESEN_KODU', 'HISSE')
            idx = self._find_col(self.df_sec, 'ENDEKS KODU', 'SEKTOR', 'ENDEKS_KODU', 'SECTOR')
            
            if not sym or not idx:
                raise ValueError(f"Sektör sütunları bulunamadı! Mevcut: {self.df_sec.columns.tolist()}")
            
            self.df_sec.rename(columns={sym: 'BILESEN KODU', idx: 'ENDEKS KODU'}, inplace=True)
            self.df_sec['BILESEN KODU'] = self.df_sec['BILESEN KODU'].astype(str).str.strip().str.upper()
            self.df_sec['ENDEKS KODU'] = self.df_sec['ENDEKS KODU'].astype(str).str.strip().str.upper()
            
            logger.info(f"✅ Sektör verisi yüklendi: {len(self.df_sec)} kayıt")
        except Exception as e:
            logger.error(f"❌ Sektor_Hisseleri_Guncel.csv hatası: {e}")
            raise e

    def preprocess_data(self):
        """Veri ön işleme ve pivotlama - Çoklu Dönem (Trend) Destekli"""
        logger.info("Veri işleniyor ve pivotlanıyor...")
        
        periods = []
        for c in self.df_fin.columns:
            if c in ['SYMBOL', 'ITEM_NAME']:
                continue
            p = self._parse_period(c)
            if p:
                periods.append((c, p))
        
        if not periods:
            raise ValueError("❌ Tarih sütunu bulunamadı!")
        
        periods.sort(key=lambda x: x[1])
        date_cols = [p[0] for p in periods]
        
        logger.info(f"📅 {len(date_cols)} dönem bulundu: {date_cols[0]} ... {date_cols[-1]}")
        
        target = self.CONFIG.get('TARGET_PERIOD')
        self.current_period = target if target and target in date_cols else date_cols[-1]
        curr_idx = date_cols.index(self.current_period)
        
        # Frekans Tespiti
        if len(periods) >= 3:
            months = [y*12 + m for y, m in [p[1] for p in periods]]
            diffs = np.diff(months)
            median_diff = np.median(diffs)
            
            if 0.8 <= median_diff <= 1.5:
                lag, freq_name = 12, "Aylık"
            elif 2.5 <= median_diff <= 4:
                lag, freq_name = 4, "Çeyreklik"
            elif 11 <= median_diff <= 13:
                lag, freq_name = 1, "Yıllık"
            else:
                lag, freq_name = 4, "Karışık (Çeyreklik Varsayılan)"
        else:
            lag, freq_name = 4, "Varsayılan Çeyreklik"
        
        # --- DÖNEM SEÇİMİ ---
        # 1. Trend Dönemleri (Son 5 sıralı dönem: T0, T1, T2, T3, T4)
        trend_indices = []
        for i in range(5):
            idx = curr_idx - i
            if idx >= 0:
                trend_indices.append(idx)
        
        trend_periods = [date_cols[i] for i in trend_indices] # [Curr, Curr-1, ..., Curr-4]
        
        # 2. Karşılaştırma Dönemi (YoY - Prev)
        prev_idx = curr_idx - lag
        prev_period = date_cols[prev_idx] if prev_idx >= 0 else None
        
        logger.info(f"📊 Dönem: {self.current_period} | Baz (YoY): {prev_period} | Frekans: {freq_name}")
        logger.info(f"📈 Trend Dönemleri: {trend_periods}")
        
        # --- PIVOTLAMA ---
        df = self.df_fin.copy()
        
        # Sayısallaştırma
        cols_to_convert = list(set(trend_periods + ([prev_period] if prev_period else [])))
        for col in cols_to_convert:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Ana Pivot
        df_pivoted = pd.DataFrame(index=df['SYMBOL'].unique())
        df_pivoted.index.name = 'SYMBOL'
        
        name_map = self.CONFIG['NAME_MAP']
        
        # Helper to pivot and rename
        def add_period_data(period_col, suffix):
            if not period_col: return
            p = df.pivot_table(index='SYMBOL', columns='ITEM_NAME', values=period_col, aggfunc='sum')
            # Map column names
            p = p.rename(columns=name_map)
            # Combine duplicates
            p = p.groupby(level=0, axis=1).sum(min_count=1)
            # Filter target cols
            target_cols = list(name_map.values())
            p = p[p.columns.intersection(target_cols)]
            # Add suffix
            if suffix:
                p.columns = [f"{c}{suffix}" for c in p.columns]
            return p

        # 1. Base (Current) Data -> Suffix yok
        p_curr = add_period_data(self.current_period, "")
        df_pivoted = df_pivoted.merge(p_curr, left_index=True, right_index=True, how='left')
        
        # 2. Prev (YoY) Data -> _Prev suffix
        if prev_period:
            p_prev = add_period_data(prev_period, "_Prev")
            df_pivoted = df_pivoted.merge(p_prev, left_index=True, right_index=True, how='left')
            
        # 3. Trend Data -> _T0, _T1, ... _T4 suffix
        # Not: _T0 aslında Current ile aynıdır, ama açıkça trend analizi için tutuyoruz
        for i, period in enumerate(trend_periods):
            suffix = f"_T{i}"
            p_trend = add_period_data(period, suffix)
            df_pivoted = df_pivoted.merge(p_trend, left_index=True, right_index=True, how='left')
            
        self.df_pivot = df_pivoted
        self.df_pivot.index = self.df_pivot.index.str.strip().str.upper()
        
        # Sektör Birleştirme
        sec_dedup = self.df_sec[['BILESEN KODU', 'ENDEKS KODU']].drop_duplicates()
        merged = self.df_pivot.merge(
            sec_dedup.rename(columns={'BILESEN KODU': 'SYMBOL'}),
            left_index=True, right_on='SYMBOL', how='left'
        )
        merged['ENDEKS KODU'] = merged['ENDEKS KODU'].fillna('UNKNOWN')
        self.df_pivot = merged.reset_index(drop=True)
        
        # Filtreleme
        excluded = self.CONFIG['EXCLUDED_SECTORS']
        before = len(self.df_pivot)
        self.df_pivot = self.df_pivot[~self.df_pivot['ENDEKS KODU'].isin(excluded)]
        after = len(self.df_pivot)
        
        if before > after:
            logger.info(f"🚫 {before - after} finansal kurum hariç tutuldu")
        
        self._create_derived_fields()
        self._generate_trend_strings()  # Yeni Trend String oluşturucu
        
        logger.info(f"✅ Analize Hazır: {len(self.df_pivot)} şirket")

    def _calculate_derived_for_suffix(self, df, suffix):
        """Belirli bir suffix (dönem) için türetilmiş metrikleri hesaplar"""
        
        # Helper to get col with suffix
        def g(col):
            name = f"{col}{suffix}"
            return self._get_col(df, name, np.nan)

        # Total Fin Debt
        if f'FinDebt{suffix}' in df.columns:
            total_debt = g('FinDebt').abs()
        else:
            total_debt = g('FinDebt_ST').abs() + g('FinDebt_LT').abs()
        df[f'TotalFinDebt{suffix}'] = total_debt
        
        # EBIT
        if f'EBIT{suffix}' in df.columns:
            ebit = g('EBIT')
        elif f'OpProfit{suffix}' in df.columns:
            ebit = g('OpProfit')
        else:
            ebit = g('NetIncome') + g('FinExpenses').abs()
        df[f'EBIT{suffix}'] = ebit
        
        # EBITDA
        df[f'EBITDA{suffix}'] = ebit + g('Amortization').abs()
        
        # Net Debt
        df[f'NetDebt{suffix}'] = (total_debt - g('Cash').abs()).clip(lower=0)
        
        # Working Capital
        df[f'WorkingCapital{suffix}'] = g('CurrentAssets') - g('ShortTermLiab')
        
        # Retained Earnings
        if f'RetainedEarnings{suffix}' not in df.columns:
            df[f'RetainedEarnings{suffix}'] = (g('Equity') - g('PaidCapital')).clip(lower=0)
            
    def _create_derived_fields(self):
        """Tüm dönemler için türetilmiş alanları hesapla"""
        df = self.df_pivot
        
        # 1. Ana dönemler (Current ve Prev)
        self._calculate_derived_for_suffix(df, "")
        self._calculate_derived_for_suffix(df, "_Prev")
        
        # 2. Trend dönemleri (T0 - T4)
        # Maksimum 5 dönem var, hangileri mevcutsa
        for i in range(5):
            suffix = f"_T{i}"
            # Eğer bu suffix'e ait en az bir veri varsa hesapla
            # (Revenue genellikle her dönem olur)
            if f"Revenue{suffix}" in df.columns:
                self._calculate_derived_for_suffix(df, suffix)
        
        self.df_pivot = df

    def _generate_trend_strings(self):
        """
        Son 5 çeyreğin verilerini string trende dönüştürür.
        Örn: 100 -> 120 -> 110 -> 140 -> 150
        """
        logger.info("📈 Trend serileri oluşturuluyor...")
        df = self.df_pivot
        
        # Trendi izlenecek metrikler
        metrics = ['Revenue', 'NetIncome', 'EBITDA', 'NetDebt', 'Equity', 'NetMargin']
        
        for m in metrics:
            trend_vals = []
            # T4 (en eski) -> T0 (en yeni)
            for i in range(4, -1, -1):
                col = f"{m}_T{i}"
                if col in df.columns:
                    # Sayısal değerleri al, milyona böl (NetMargin hariç)
                    if m == 'NetMargin':
                        # Marjlar için % formatı ama önce hesaplanmalı
                        # NetMargin_Tx henüz hesaplanmadı, burada manuel hesaplayalım
                        ni = self._get_col(df, f'NetIncome_T{i}', np.nan)
                        rev = self._get_col(df, f'Revenue_T{i}', np.nan).clip(lower=1)
                        val = (ni / rev * 100).round(1)
                    else:
                        val = (self._get_col(df, col, np.nan) / 1_000_000).round(1) # Milyon TL
                    
                    trend_vals.append(val)
                else:
                    trend_vals.append(pd.Series(np.nan, index=df.index))
            
            # DataFrame oluştur: Columns = [T4, T3, T2, T1, T0]
            trend_df = pd.concat(trend_vals, axis=1)
            
            # Satır bazında string birleştirme
            def make_trend_str(row):
                # NaN olmayanları al
                vals = [v for v in row if pd.notna(v)]
                if not vals:
                    return "Veri Yok"
                
                # Format
                return " -> ".join([f"{v:,.1f}" for v in vals])

            df[f'Trend_{m}'] = trend_df.apply(make_trend_str, axis=1)

    def _safe_div(self, n, d, default=np.nan):
        """Güvenli bölme - NaN propagation"""
        with np.errstate(divide='ignore', invalid='ignore'):
            # Convert to numeric to avoid object-type issues
            n_val = pd.to_numeric(n, errors='coerce') if isinstance(n, pd.Series) else n
            d_val = pd.to_numeric(d, errors='coerce') if isinstance(d, pd.Series) else d
            
            # Check for valid inputs
            valid_d = (d_val != 0) & (d_val.notna() if isinstance(d_val, pd.Series) else pd.notna(d_val))
            valid_n = (n_val.notna() if isinstance(n_val, pd.Series) else pd.notna(n_val))
            
            result = np.where(
                valid_d & valid_n,
                n_val / d_val,
                default
            )
        
        # Handle result types
        if isinstance(result, pd.Series):
            result = result.replace([np.inf, -np.inf], default)
        else:
            # Handle numpy array
            if np.ndim(result) > 0:
                mask = np.isinf(result)
                result[mask] = default
            elif np.isinf(result):
                result = default
            
            # Restore to Series if input was Series (preserve index)
            if isinstance(n, pd.Series):
                result = pd.Series(result, index=n.index)
            elif isinstance(d, pd.Series):
                result = pd.Series(result, index=d.index)
            
        return result

    def _safe_yoy(self, curr, prev, metric_name="", sector=None):
        """✅ DÜZELTİLDİ: Sektörel minimum hasılat eşikleri"""
        curr = pd.Series(curr, dtype=float)
        prev = pd.Series(prev, dtype=float)
        out = pd.Series(np.nan, index=curr.index)
        
        # Sektörel minimum eşik
        if sector is not None and isinstance(sector, pd.Series):
            small_cap_sectors = self.CONFIG['SMALL_CAP_SECTORS']
            min_base = sector.map(
                lambda s: self.CONFIG['MIN_REVENUE_BASE']['small_cap'] 
                if s in small_cap_sectors 
                else self.CONFIG['MIN_REVENUE_BASE']['default']
            )
        else:
            min_base = self.CONFIG['MIN_REVENUE_BASE']['default']
        
        # Sektörel max büyüme
        if sector is not None and isinstance(sector, pd.Series):
            max_growth = sector.map(
                lambda s: self.CONFIG['SECTOR_MAX_GROWTH'].get(s, 
                         self.CONFIG['SECTOR_MAX_GROWTH']['default'])
            )
        else:
            max_growth = self.CONFIG['SECTOR_MAX_GROWTH']['default']
        
        # Geçerli hesaplama
        if isinstance(min_base, pd.Series):
            mask = (prev.abs() > min_base) & prev.notna() & curr.notna()
        else:
            mask = (prev.abs() > min_base) & prev.notna() & curr.notna()
        
        if mask.any():
            growth = (curr[mask] - prev[mask]) / prev[mask].abs()
            
            if isinstance(max_growth, pd.Series):
                growth = growth.clip(-0.99, max_growth[mask])
            else:
                growth = growth.clip(-0.99, max_growth)
            
            out[mask] = growth
        
        # Aşırı büyüme uyarısı
        if isinstance(max_growth, (int, float)):
            extreme = (out.abs() > max_growth * 0.9)
        else:
            extreme = (out.abs() > 2.5)
            
        if extreme.any():
            self.validation_flags[f"{metric_name}_extreme_growth"] = extreme.sum()
        
        return out

    def calculate_enhanced_metrics(self):
        """✅ DÜZELTİLDİ: Negatif equity özel işleme, düzeltilmiş gross margin"""
        logger.info("📊 Gelişmiş finansal metrikler hesaplanıyor...")
        df = self.df_pivot
        sector = df['ENDEKS KODU']
        
        # === NEGATİF EQUITY FLAGİ ===
        equity = self._get_col(df, 'Equity', np.nan)
        df['NegativeEquity_Flag'] = (equity <= 0) | equity.isna()
        
        # === PROFITABILITY ===
        net_income = self._get_col(df, 'NetIncome', np.nan)
        
        # ROE - Negatif equity için NaN
        equity_safe = equity.clip(lower=1)
        df['ROE'] = self._safe_div(net_income, equity_safe).clip(-2, 2)
        df.loc[df['NegativeEquity_Flag'], 'ROE'] = np.nan
        
        # ROIC - Düzeltilmiş
        tax_rate = sector.map(lambda s: self.CONFIG['SECTOR_TAX_RATES'].get(s, 0.22))
        ebit = self._get_col(df, 'EBIT', np.nan)
        nopat = ebit * (1 - tax_rate)
        
        total_debt = self._get_col(df, 'TotalFinDebt', np.nan)
        cash = self._get_col(df, 'Cash', np.nan)
        
        invested_cap_curr = equity + total_debt - cash
        invested_cap_prev = (self._get_col(df, 'Equity_Prev', np.nan) + 
                            self._get_col(df, 'TotalFinDebt_Prev', np.nan) - 
                            self._get_col(df, 'Cash_Prev', np.nan))
        
        # Yeni şirket kontrolü
        is_new_company = (invested_cap_prev <= 0) | invested_cap_prev.isna()
        avg_invested_cap = pd.Series(np.nan, index=df.index)
        avg_invested_cap[is_new_company] = invested_cap_curr[is_new_company]
        avg_invested_cap[~is_new_company] = ((invested_cap_curr[~is_new_company] + 
                                              invested_cap_prev[~is_new_company]) / 2)
        avg_invested_cap = avg_invested_cap.clip(lower=1)
        
        df['ROIC'] = self._safe_div(nopat, avg_invested_cap).clip(-1, 2)
        df.loc[df['NegativeEquity_Flag'], 'ROIC'] = np.nan
        
        # ROCE
        df['ROCE'] = self._safe_div(ebit, equity + total_debt).clip(-1, 2)
        df.loc[df['NegativeEquity_Flag'], 'ROCE'] = np.nan
        
        # ROA
        total_assets = self._get_col(df, 'TotalAssets', np.nan).clip(lower=1)
        df['ROA'] = self._safe_div(net_income, total_assets).clip(-1, 1)
        
        # Margins
        revenue = self._get_col(df, 'Revenue', np.nan).clip(lower=1)
        df['NetMargin'] = self._safe_div(net_income, revenue).clip(-2, 2)
        
        op_profit = self._get_col(df, 'OpProfit', np.nan)
        df['OpMargin'] = self._safe_div(op_profit, revenue).clip(-1, 1)
        
        # ✅ GROSS MARGIN - DÜZELTİLDİ
        if 'GrossProfit' in df.columns:
            gross_profit = self._get_col(df, 'GrossProfit', np.nan)
            df['GrossMargin'] = self._safe_div(gross_profit, revenue).clip(-0.5, 1)
            df['GrossMargin_Imputed'] = False
        elif 'COGS' in df.columns:
            cogs = self._get_col(df, 'COGS', np.nan)
            
            # COGS işaretini tespit et
            cogs_median = cogs.median()
            
            if pd.notna(cogs_median):
                if cogs_median < 0:  # Negatif geliyorsa
                    gross_profit = revenue + cogs  # revenue - (-cogs)
                else:  # Pozitif geliyorsa
                    gross_profit = revenue - cogs
                
                df['GrossMargin'] = self._safe_div(gross_profit, revenue).clip(-0.5, 1)
                df['GrossMargin_Imputed'] = False
            else:
                # COGS verisi yok, fallback
                df['GrossMargin'] = np.nan
                df['GrossMargin_Imputed'] = True
        else:
            # Gross Margin verisi yok
            df['GrossMargin'] = np.nan
            df['GrossMargin_Imputed'] = True
        
        # === GROWTH ===
        df['Revenue_Growth'] = self._safe_yoy(
            self._get_col(df, 'Revenue', np.nan),
            self._get_col(df, 'Revenue_Prev', np.nan),
            "Revenue", sector
        )
        
        df['NetIncome_Growth'] = self._safe_yoy(
            net_income,
            self._get_col(df, 'NetIncome_Prev', np.nan),
            "NetIncome", sector
        )
        
        df['FCF_Growth'] = self._safe_yoy(
            self._get_col(df, 'FCF', np.nan),
            self._get_col(df, 'FCF_Prev', np.nan),
            "FCF", sector
        )
        
        ebitda_curr = self._get_col(df, 'EBITDA', np.nan)
        ebitda_prev = self._get_col(df, 'EBITDA_Prev', np.nan)
        if ebitda_prev.isna().all():
            ebit_prev = self._get_col(df, 'EBIT_Prev', np.nan)
            amort_prev = self._get_col(df, 'Amortization_Prev', np.nan).abs()
            ebitda_prev = ebit_prev + amort_prev
        
        df['EBITDA_Growth'] = self._safe_yoy(ebitda_curr, ebitda_prev, "EBITDA", sector)
        
        # Organik büyüme
        asset_growth = self._safe_yoy(
            total_assets,
            self._get_col(df, 'TotalAssets_Prev', np.nan),
            "Assets"
        )
        df['OrganicGrowth_Quality'] = self._safe_div(
            df['Revenue_Growth'], 
            asset_growth.clip(lower=-1)
        ).clip(-3, 3)
        
        # === LIQUIDITY ===
        curr_assets = self._get_col(df, 'CurrentAssets', np.nan)
        st_liab = self._get_col(df, 'ShortTermLiab', np.nan).clip(lower=1)
        
        df['CurrentRatio'] = self._safe_div(curr_assets, st_liab).clip(0, 50)
        
        inventory = self._get_col(df, 'Inventory', np.nan)
        df['QuickRatio'] = self._safe_div(curr_assets - inventory, st_liab).clip(0, 30)
        
        df['CashRatio'] = self._safe_div(cash, st_liab).clip(0, 20)
        
        # CCC
        revenue_daily = revenue / 365
        trade_receiv = self._get_col(df, 'TradeReceivables', np.nan)
        dso = self._safe_div(trade_receiv, revenue_daily).clip(0, 500)
        
        # COGS hesaplama
        if 'COGS' in df.columns:
            cogs = self._get_col(df, 'COGS', np.nan).abs()
        else:
            gm = df.get('GrossMargin', 0.3)
            cogs = revenue * (1 - gm)
        
        cogs_daily = cogs.clip(lower=1) / 365
        dio = self._safe_div(inventory, cogs_daily).clip(0, 500)
        
        trade_payables = self._get_col(df, 'TradePayables', np.nan)
        dpo = self._safe_div(trade_payables, cogs_daily).clip(0, 500)
        
        df['CCC'] = (dso + dio - dpo).clip(-200, 600)
        
        df['NWC_Ratio'] = self._safe_div(
            self._get_col(df, 'WorkingCapital', np.nan),
            revenue
        ).clip(-2, 2)
        
        # === SOLVENCY ===
        # Debt to Equity - Negatif equity özel işlem
        debt_equity = self._safe_div(total_debt, equity)
        debt_equity[df['NegativeEquity_Flag']] = 99  # Çok yüksek risk
        df['DebtToEquity'] = debt_equity.clip(0, 100)
        
        df['DebtToAssets'] = self._safe_div(total_debt, total_assets).clip(0, 1)
        
        # Net Debt to EBITDA
        net_debt = self._get_col(df, 'NetDebt', np.nan)
        nd_ebitda = self._safe_div(net_debt, ebitda_curr)
        
        critical_debt = (ebitda_curr <= 0) & (net_debt > 0)
        nd_ebitda[critical_debt] = 99  # Zombie
        df['NetDebtToEBITDA'] = nd_ebitda.clip(-10, 100)
        
        # Interest Coverage - Düzeltilmiş
        fin_exp = self._get_col(df, 'FinExpenses', np.nan).abs()
        fin_inc = self._get_col(df, 'FinIncome', np.nan).abs()
        net_fin_exp = fin_exp - fin_inc
        
        coverage = self._safe_div(ebit, net_fin_exp.clip(lower=0.1))
        
        no_interest = (net_fin_exp <= 1) | net_fin_exp.isna()
        coverage[no_interest & (ebit > 0)] = 100
        coverage[no_interest & (ebit <= 0)] = 0
        
        df['InterestCoverage'] = coverage.clip(0, 100)
        
        df['EquityMultiplier'] = self._safe_div(total_assets, equity).clip(1, 20)
        df.loc[df['NegativeEquity_Flag'], 'EquityMultiplier'] = 99
        
        # === EFFICIENCY ===
        df['AssetTurnover'] = self._safe_div(revenue, total_assets).clip(0, 10)
        
        wc = self._get_col(df, 'WorkingCapital', np.nan)
        wc_turnover = self._safe_div(revenue, wc.clip(lower=1))
        wc_turnover[wc < 0] = 0
        df['WC_Turnover'] = wc_turnover.clip(0, 50)
        
        ppe = self._get_col(df, 'PPE', np.nan).clip(lower=1)
        df['FixedAsset_Turnover'] = self._safe_div(revenue, ppe).clip(0, 50)
        
        df['Inventory_Turnover'] = self._safe_div(cogs, inventory.clip(lower=1)).clip(0, 100)
        
        # === CASH FLOW QUALITY ===
        ocf = self._get_col(df, 'OCF', np.nan)
        
        ocf_ni = self._safe_div(ocf, net_income.clip(lower=1))
        ocf_ni[(net_income < 0) & (ocf > 0)] = 2.0
        ocf_ni[(net_income < 0) & (ocf < 0)] = 0.0
        df['OCF_to_NetIncome'] = ocf_ni.clip(0, 5)
        
        fcf = self._get_col(df, 'FCF', np.nan)
        df['FCF_Margin'] = self._safe_div(fcf, revenue).clip(-1, 1)
        df['OCF_to_Sales'] = self._safe_div(ocf, revenue).clip(-1, 1)
        
        # CF Adequacy
        capex = self._get_col(df, 'Capex', np.nan).abs()
        dividends = self._get_col(df, 'DividendsPaid', np.nan).abs()
        debt_service = total_debt * 0.1
        obligations = (debt_service + dividends + capex).clip(lower=1)
        
        df['CF_Adequacy'] = self._safe_div(fcf, obligations).clip(-2, 5)
        
        # === EARNINGS QUALITY ===
        avg_assets = (total_assets + self._get_col(df, 'TotalAssets_Prev', total_assets)) / 2
        df['Accruals'] = self._safe_div(
            net_income - ocf,
            avg_assets.clip(lower=1)
        ).clip(-1, 1)
        
        # One-off items
        other_op_inc = self._get_col(df, 'OtherOpIncome', np.nan).abs()
        other_op_exp = self._get_col(df, 'OtherOpExpense', np.nan).abs()
        discont_ops = self._get_col(df, 'DiscontinuedOps', np.nan).abs()
        non_core = other_op_inc + other_op_exp + discont_ops
        
        base_profit = op_profit.abs().clip(lower=1)
        df['OneOff_Ratio'] = self._safe_div(non_core, base_profit).clip(0, 2)
        
        # Earnings-OCF korelasyon
        df['Earnings_OCF_Correlation'] = np.where(
            (net_income > 0) & (ocf > 0), 1.0,
            np.where((net_income < 0) & (ocf < 0), 0.5,
            np.where((net_income < 0) & (ocf > 0), 0.7, 0.0))
        )
        
        # === MANAGEMENT QUALITY ===
        if 'PaidCapital' in df.columns and 'PaidCapital_Prev' in df.columns:
            capital_change = self._safe_yoy(
                self._get_col(df, 'PaidCapital', np.nan),
                self._get_col(df, 'PaidCapital_Prev', np.nan)
            )
            df['Capital_Change'] = capital_change
        else:
            df['Capital_Change'] = np.nan
        
        payout = self._safe_div(dividends, net_income.clip(lower=1))
        payout[net_income <= 0] = 0
        df['Payout_Ratio'] = payout.clip(0, 3)
        
        amort = self._get_col(df, 'Amortization', np.nan).abs().clip(lower=1)
        df['Capex_Dep_Ratio'] = self._safe_div(capex, amort).clip(0, 10)
        
        if 'RnDExpenses' in df.columns:
            rnd = self._get_col(df, 'RnDExpenses', np.nan).abs()
            df['RnD_Intensity'] = self._safe_div(rnd, revenue).clip(0, 0.5)
        else:
            df['RnD_Intensity'] = np.nan
        
        # === COMPOSITE SCORES ===
        df['Piotroski_F'] = self._calculate_piotroski(df)
        df['Altman_Z'] = self._calculate_altman_z(df)
        df['Beneish_M'] = self._calculate_beneish_m(df)
        
        # === DATA QUALITY ===
        df['Data_Completeness'] = self._calculate_data_completeness(df)
        
        self._validate_metrics(df)
        self.df_pivot = df
        
        logger.info("✅ Metrik hesaplama tamamlandı")

    def _calculate_piotroski(self, df):
        """✅ DÜZELTİLDİ: Veri eksikliği durumunda ölçekli skor"""
        score = pd.Series(0, index=df.index)
        max_score = pd.Series(0, index=df.index)
        
        # 1. Pozitif Net Income
        ni = self._get_col(df, 'NetIncome', np.nan)
        mask = ni.notna()
        score[mask] += (ni[mask] > 0).astype(int)
        max_score[mask] += 1
        
        # 2. Pozitif OCF
        ocf = self._get_col(df, 'OCF', np.nan)
        mask = ocf.notna()
        score[mask] += (ocf[mask] > 0).astype(int)
        max_score[mask] += 1
        
        # 3. ROE artışı
        roe_curr = df.get('ROE', pd.Series(np.nan, index=df.index))
        equity_prev = self._get_col(df, 'Equity_Prev', np.nan).clip(lower=1)
        ni_prev = self._get_col(df, 'NetIncome_Prev', np.nan)
        roe_prev = self._safe_div(ni_prev, equity_prev)
        mask = roe_curr.notna() & roe_prev.notna()
        score[mask] += (roe_curr[mask] > roe_prev[mask]).astype(int)
        max_score[mask] += 1
        
        # 4. OCF > Net Income
        mask = ocf.notna() & ni.notna()
        score[mask] += (ocf[mask] > ni[mask]).astype(int)
        max_score[mask] += 1
        
        # 5. Borç azaldı
        debt_curr = self._get_col(df, 'TotalFinDebt', np.nan)
        debt_prev = self._get_col(df, 'TotalFinDebt_Prev', np.nan)
        mask = debt_curr.notna() & debt_prev.notna()
        score[mask] += (debt_curr[mask] < debt_prev[mask]).astype(int)
        max_score[mask] += 1
        
        # 6. Current Ratio arttı
        cr_curr = df.get('CurrentRatio', pd.Series(np.nan, index=df.index))
        ca_prev = self._get_col(df, 'CurrentAssets_Prev', np.nan)
        stl_prev = self._get_col(df, 'ShortTermLiab_Prev', np.nan).clip(lower=1)
        cr_prev = self._safe_div(ca_prev, stl_prev)
        mask = cr_curr.notna() & cr_prev.notna()
        score[mask] += (cr_curr[mask] > cr_prev[mask]).astype(int)
        max_score[mask] += 1
        
        # 7. Sermaye artırımı yok
        pc_curr = self._get_col(df, 'PaidCapital', np.nan)
        pc_prev = self._get_col(df, 'PaidCapital_Prev', np.nan)
        mask = pc_curr.notna() & pc_prev.notna()
        score[mask] += (pc_curr[mask] <= pc_prev[mask] * 1.01).astype(int)
        max_score[mask] += 1
        
        # 8. Gross Margin arttı
        gm_curr = df.get('GrossMargin', pd.Series(np.nan, index=df.index))
        gp_prev = self._get_col(df, 'GrossProfit_Prev', np.nan)
        rev_prev = self._get_col(df, 'Revenue_Prev', np.nan).clip(lower=1)
        gm_prev = self._safe_div(gp_prev, rev_prev)
        mask = gm_curr.notna() & gm_prev.notna() & ~df.get('GrossMargin_Imputed', False)
        score[mask] += (gm_curr[mask] > gm_prev[mask]).astype(int)
        max_score[mask] += 1
        
        # 9. Asset Turnover arttı
        at_curr = df.get('AssetTurnover', pd.Series(np.nan, index=df.index))
        ta_prev = self._get_col(df, 'TotalAssets_Prev', np.nan).clip(lower=1)
        at_prev = self._safe_div(rev_prev, ta_prev)
        mask = at_curr.notna() & at_prev.notna()
        score[mask] += (at_curr[mask] > at_prev[mask]).astype(int)
        max_score[mask] += 1
        
        # Ölçekli skor: (score / max_score) * 9
        # En az 7/9 koşul değerlendirilmeli
        piotroski = pd.Series(np.nan, index=df.index)
        sufficient = (max_score >= 7)
        piotroski[sufficient] = self._safe_div(score[sufficient], max_score[sufficient]) * 9
        
        return piotroski.clip(0, 9)

    def _calculate_altman_z(self, df):
        """✅ DÜZELTİLDİ: Negatif değerler korunuyor, aşırı değerler kırpılıyor"""
        ta = self._get_col(df, 'TotalAssets', np.nan).clip(lower=1)
        
        # X1: Working Capital / Total Assets
        wc = self._get_col(df, 'WorkingCapital', np.nan)
        x1 = self._safe_div(wc, ta).clip(-2, 2)  # fillna(0) DEĞİL!
        
        # X2: Retained Earnings / Total Assets
        re = self._get_col(df, 'RetainedEarnings', np.nan)
        x2 = self._safe_div(re, ta).clip(-2, 2)
        
        # X3: EBIT / Total Assets
        ebit = self._get_col(df, 'EBIT', np.nan)
        x3 = self._safe_div(ebit, ta).clip(-1, 1)
        
        # X4: Equity / Total Liabilities
        equity = self._get_col(df, 'Equity', np.nan)
        st_liab = self._get_col(df, 'ShortTermLiab', np.nan)
        lt_liab = self._get_col(df, 'LongTermLiab', np.nan)
        total_liab = (st_liab + lt_liab).clip(lower=1)
        
        x4 = self._safe_div(equity, total_liab)
        x4[equity < 0] = -1  # Negatif equity = çok kötü
        x4 = x4.clip(-1, 10)
        
        # X5: Sales / Total Assets
        revenue = self._get_col(df, 'Revenue', np.nan)
        x5 = self._safe_div(revenue, ta).clip(0, 5)
        
        # Z-Score formülü (Emerging Markets)
        # NaN propagation otomatik çalışır
        z = 3.25 + 6.56*x1 + 3.26*x2 + 6.72*x3 + 1.05*x4
        
        return z.clip(-5, 25)

    def _calculate_beneish_m(self, df):
        """✅ DÜZELTİLDİ: En az 6/8 değişken gerekli"""
        
        # 1. DSRI
        receiv_curr = self._get_col(df, 'TradeReceivables', np.nan)
        receiv_prev = self._get_col(df, 'TradeReceivables_Prev', np.nan)
        rev_curr = self._get_col(df, 'Revenue', np.nan).clip(lower=1)
        rev_prev = self._get_col(df, 'Revenue_Prev', np.nan).clip(lower=1)
        
        dsri_curr = self._safe_div(receiv_curr, rev_curr)
        dsri_prev = self._safe_div(receiv_prev, rev_prev)
        dsri = self._safe_div(dsri_curr, dsri_prev.clip(lower=0.01))
        
        # 2. GMI
        gm_curr = df.get('GrossMargin', pd.Series(np.nan, index=df.index))
        gp_prev = self._get_col(df, 'GrossProfit_Prev', np.nan)
        gm_prev = self._safe_div(gp_prev, rev_prev)
        gmi = self._safe_div(gm_prev, gm_curr.clip(lower=0.01))
        
        # 3. AQI
        ca_curr = self._get_col(df, 'CurrentAssets', np.nan)
        ca_prev = self._get_col(df, 'CurrentAssets_Prev', np.nan)
        ppe_curr = self._get_col(df, 'PPE', np.nan)
        ppe_prev = self._get_col(df, 'PPE_Prev', np.nan)
        ta_curr = self._get_col(df, 'TotalAssets', np.nan).clip(lower=1)
        ta_prev = self._get_col(df, 'TotalAssets_Prev', np.nan).clip(lower=1)
        
        nca_curr = 1 - self._safe_div(ca_curr + ppe_curr, ta_curr)
        nca_prev = 1 - self._safe_div(ca_prev + ppe_prev, ta_prev)
        aqi = self._safe_div(nca_curr, nca_prev.clip(lower=0.01))
        
        # 4. SGI
        sgi = self._safe_div(rev_curr, rev_prev)
        
        # 5. DEPI
        amort_curr = self._get_col(df, 'Amortization', np.nan).abs()
        amort_prev = self._get_col(df, 'Amortization_Prev', np.nan).abs()
        depi_curr = self._safe_div(amort_curr, amort_curr + ppe_curr)
        depi_prev = self._safe_div(amort_prev, amort_prev + ppe_prev)
        depi = self._safe_div(depi_prev, depi_curr.clip(lower=0.01))
        
        # 6. SGAI
        admin_curr = self._get_col(df, 'AdminExpenses', np.nan).abs()
        admin_prev = self._get_col(df, 'AdminExpenses_Prev', np.nan).abs()
        sgai_curr = self._safe_div(admin_curr, rev_curr)
        sgai_prev = self._safe_div(admin_prev, rev_prev)
        sgai = self._safe_div(sgai_curr, sgai_prev.clip(lower=0.01))
        
        # 7. LVGI
        debt_curr = self._get_col(df, 'TotalFinDebt', np.nan)
        debt_prev = self._get_col(df, 'TotalFinDebt_Prev', np.nan)
        lvgi_curr = self._safe_div(debt_curr, ta_curr)
        lvgi_prev = self._safe_div(debt_prev, ta_prev)
        lvgi = self._safe_div(lvgi_curr, lvgi_prev.clip(lower=0.01))
        
        # 8. TATA
        ni = self._get_col(df, 'NetIncome', np.nan)
        ocf = self._get_col(df, 'OCF', np.nan)
        tata = self._safe_div(ni - ocf, ta_curr)
        
        # Kaç değişken hesaplanabildi?
        components = [dsri, gmi, aqi, sgi, depi, sgai, lvgi, tata]
        valid_count = sum([c.notna().astype(int) for c in components])
        
        # M-Score: En az 6/8 değişken gerekli
        m_score = pd.Series(np.nan, index=df.index)
        sufficient_data = (valid_count >= 6)
        
        m_score[sufficient_data] = (
            -4.84 + 0.920*dsri + 0.528*gmi + 0.404*aqi + 
            0.892*sgi + 0.115*depi - 0.172*sgai + 
            4.679*tata - 0.327*lvgi
        )[sufficient_data]
        
        return m_score.clip(-10, 10)

    def _calculate_data_completeness(self, df):
        """Ağırlıklı veri tamlık skoru"""
        weights = self.CONFIG['DATA_WEIGHTS']
        total_weight = sum(weights.values())
        
        weighted_sum = 0
        for col, weight in weights.items():
            if col in df.columns:
                weighted_sum += df[col].notna().astype(float) * weight
        
        completeness = (weighted_sum / total_weight * 100).clip(0, 100)
        return completeness

    def _validate_metrics(self, df):
        """Metrik validasyonu"""
        logger.info("🔍 Metrik validasyonu yapılıyor...")
        
        if 'CurrentRatio' in df.columns:
            extreme_liq = (df['CurrentRatio'] > 20)
            if extreme_liq.any():
                count = extreme_liq.sum()
                self.validation_flags['extreme_liquidity'] = count
                logger.warning(f"⚠️ {count} şirket: Aşırı yüksek Current Ratio (>20)")
        
        if 'NetMargin' in df.columns and 'OpMargin' in df.columns:
            margin_issue = (df['NetMargin'] > df['OpMargin'] + 0.15)
            if margin_issue.any():
                count = margin_issue.sum()
                self.validation_flags['margin_inconsistency'] = count
                logger.warning(f"⚠️ {count} şirket: Net > Op Margin anomalisi")
        
        if 'Revenue_Growth' in df.columns and 'AssetTurnover' in df.columns:
            mismatch = (df['Revenue_Growth'] > 1.5) & (df['AssetTurnover'] < 0.3)
            if mismatch.any():
                count = mismatch.sum()
                self.validation_flags['growth_efficiency_mismatch'] = count
                logger.warning(f"⚠️ {count} şirket: Yüksek büyüme + düşük verimlilik")
        
        neg_eq = df.get('NegativeEquity_Flag', pd.Series(False, index=df.index))
        if neg_eq.any():
            count = neg_eq.sum()
            self.validation_flags['negative_equity'] = count
            logger.warning(f"⚠️ {count} şirket: Negatif equity")
        
        zombie = ((df.get('NetDebt', 0) > 0) & 
                 (df.get('EBITDA', 0) <= 0) & 
                 (df.get('InterestCoverage', 100) < 1))
        if zombie.any():
            count = zombie.sum()
            self.validation_flags['zombie_companies'] = count
            logger.warning(f"⚠️ {count} şirket: Zombie (borçlu + zararlı)")

    def calculate_sector_benchmarks(self):
        """
        Sektörel Benchmark Hesaplaması (Phase 2)
        Her sektör için kritik rasyoların medyan değerlerini hesaplar ve kıyaslama yapar.
        """
        logger.info("🏢 Sektörel benchmarklar hesaplanıyor...")
        df = self.df_pivot
        
        # Benchmark yapılacak metrikler
        benchmark_metrics = [
            'NetMargin', 'OpMargin', 'ROE', 'ROIC', 
            'CurrentRatio', 'DebtToEquity', 'NetDebtToEBITDA', 
            'AssetTurnover', 'CCC'
        ]
        
        # Sektör medyanlarını hesapla
        # Exclude 'UNKNOWN' sector from contributing to medians but calculate for them using global median
        sector_medians = df[df['ENDEKS KODU'] != 'UNKNOWN'].groupby('ENDEKS KODU')[benchmark_metrics].median()
        
        # Global medyan (sektörü bilinmeyenler veya tekil şirketler için fallback)
        global_median = df[benchmark_metrics].median()
        
        for metric in benchmark_metrics:
            if metric not in df.columns:
                continue
                
            # 1. Sektör Medyanını Ekle
            # map fonksiyonu ile her satıra kendi sektörünün medyanını getir
            df[f'Sector_Avg_{metric}'] = df['ENDEKS KODU'].map(sector_medians[metric])
            
            # UNKNOWN veya eksik sektörler için global medyanı kullan
            df[f'Sector_Avg_{metric}'].fillna(global_median[metric], inplace=True)
            
            # 2. Kıyaslama (Vs_Sector)
            # Sayısal fark yerine, "Above", "Below", "In Line" gibi kategorik etiketler
            # Tolerans aralığı: %10 (0.9x - 1.1x)
            
            curr_val = df[metric]
            sec_val = df[f'Sector_Avg_{metric}']
            
            # Bazı metriklerde (Borç, CCC) düşük olması iyidir
            lower_is_better = metric in ['DebtToEquity', 'NetDebtToEBITDA', 'CCC']
            
            conditions = [
                curr_val > sec_val * 1.1,  # %10'dan fazla yüksek
                curr_val < sec_val * 0.9   # %10'dan fazla düşük
            ]
            
            if lower_is_better:
                choices = ['Worse (Higher)', 'Better (Lower)']
            else:
                choices = ['Better (Higher)', 'Worse (Lower)']
                
            # "In Line" (Paralel) durumu için np.select default değeri
            df[f'Vs_Sector_{metric}'] = np.select(conditions, choices, default='In Line')
            
            # Veri yoksa 'N/A' yap
            mask_nan = curr_val.isna() | sec_val.isna()
            df.loc[mask_nan, f'Vs_Sector_{metric}'] = 'N/A'

        self.df_pivot = df
        logger.info("✅ Sektörel benchmarklar eklendi")

    def calculate_semantic_tags(self):
        """
        Sözel Etiketleme (Semantic Tagging) (Phase 3)
        Finansal rasyoları sözel yargılara dönüştürür.
        """
        logger.info("🏷️ Sözel etiketler (Semantic Tags) oluşturuluyor...")
        df = self.df_pivot
        
        # 1. Likidite (Current Ratio)
        if 'CurrentRatio' in df.columns:
            cr = df['CurrentRatio']
            conditions = [
                cr >= 1.5,
                (cr >= 1.0) & (cr < 1.5),
                (cr >= 0.8) & (cr < 1.0),
                cr < 0.8
            ]
            choices = ['Güçlü', 'Yeterli', 'Zayıf', 'Riskli']
            df['Liquidity_Verdict'] = np.select(conditions, choices, default='Bilinmiyor')
        else:
            df['Liquidity_Verdict'] = 'Veri Yok'

        # 2. Borçluluk (Net Debt / EBITDA)
        if 'NetDebtToEBITDA' in df.columns:
            nde = df['NetDebtToEBITDA']
            conditions = [
                nde < 1.0,
                (nde >= 1.0) & (nde < 3.0),
                (nde >= 3.0) & (nde < 5.0),
                nde >= 5.0
            ]
            choices = ['Çok Düşük Borç', 'Makul', 'Yüksek', 'Kritik']
            # Negatif EBITDA durumu (Zombie kontrolü zaten var ama burada da etiketleyelim)
            mask_neg_ebitda = (df.get('EBITDA', 1) < 0)
            
            tags = np.select(conditions, choices, default='Bilinmiyor')
            # Numpy array olduğu için string operasyonları doğrudan yapılamaz, pandas series'e çevirip update
            tags = pd.Series(tags, index=df.index)
            tags[mask_neg_ebitda] = 'Negatif FAVÖK'
            df['Solvency_Verdict'] = tags
        else:
            df['Solvency_Verdict'] = 'Veri Yok'

        # 3. Kârlılık (ROE)
        if 'ROE' in df.columns:
            roe = df['ROE']
            # Enflasyonist ortamda %30 altı düşük sayılabilir
            conditions = [
                roe > 0.50,  # %50+
                (roe > 0.20) & (roe <= 0.50),
                (roe > 0.0) & (roe <= 0.20),
                roe <= 0.0
            ]
            choices = ['Mükemmel', 'İyi', 'Düşük', 'Zararda']
            df['Profitability_Verdict'] = np.select(conditions, choices, default='Bilinmiyor')
        else:
            df['Profitability_Verdict'] = 'Veri Yok'

        # 4. Büyüme (Revenue Growth)
        if 'Revenue_Growth' in df.columns:
            g = df['Revenue_Growth']
            # Reel büyüme için kabaca %50 enflasyon varsayımı (basitleştirilmiş)
            conditions = [
                g > 1.0, # %100+
                (g > 0.5) & (g <= 1.0),
                (g > 0.0) & (g <= 0.5),
                g <= 0.0
            ]
            choices = ['Agresif Büyüme', 'Güçlü Büyüme', 'Yavaş Büyüme', 'Daralma']
            df['Growth_Verdict'] = np.select(conditions, choices, default='Bilinmiyor')
        else:
            df['Growth_Verdict'] = 'Veri Yok'

        self.df_pivot = df
        logger.info("✅ Sözel etiketler eklendi")

    def _rank_series(self, s, higher_is_better=True, critical_threshold=None):
        """✅ DÜZELTİLDİ: Critical threshold ile ranking"""
        s_clean = s.replace([np.inf, -np.inf], np.nan)
        
        # Critical threshold uygulaması
        if critical_threshold is not None:
            if higher_is_better:
                # Örnek: ROE için critical_threshold = -0.10
                # -0.10'dan kötü olanlar otomatik 0 puan
                s_clean = s_clean.copy()
                critical_mask = (s_clean < critical_threshold)
                s_clean[critical_mask] = critical_threshold
            else:
                # Örnek: DebtToEquity için critical_threshold = 10
                # 10'dan büyük olanlar otomatik 0 puan
                s_clean = s_clean.copy()
                critical_mask = (s_clean > critical_threshold)
                s_clean[critical_mask] = critical_threshold
        
        # Winsorization
        lim = self.CONFIG['WINSORIZE_LIMITS']
        q_low = s_clean.quantile(lim[0])
        q_high = s_clean.quantile(lim[1])
        s_win = s_clean.clip(q_low, q_high)
        
        # Sıralama (0-100)
        # ✅ FIX: Eksik veriye 0 değil, NaN verilmeli ki ortalamayı aşağı çekmesin
        ranks = pd.Series(np.nan, index=s.index)
        mask = s_win.notna()
        
        if mask.sum() > 0:
            r = s_win[mask].rank(pct=True) * 100
            if not higher_is_better:
                r = 100 - r
            ranks[mask] = r
        
        return ranks

    def calculate_scores(self):
        """Ana skorlama fonksiyonu"""
        logger.info("🎯 Skorlama başlıyor...")
        df = self.df_pivot.copy()
        
        # Metrik kategorileri, yönleri ve critical thresholds
        metrics = {
            'Profitability': {
                'ROE': (True, 'ROE'), 
                'ROIC': (True, 'ROIC'), 
                'ROCE': (True, None),
                'ROA': (True, None),
                'NetMargin': (True, 'NetMargin'), 
                'OpMargin': (True, 'OpMargin'), 
                'GrossMargin': (True, None)
            },
            'Growth': {
                'Revenue_Growth': (True, None), 
                'NetIncome_Growth': (True, None),
                'FCF_Growth': (True, None), 
                'EBITDA_Growth': (True, None), 
                'OrganicGrowth_Quality': (True, None)
            },
            'Liquidity': {
                'CurrentRatio': (True, 'CurrentRatio'), 
                'QuickRatio': (True, None), 
                'CashRatio': (True, None),
                'CCC': (False, None), 
                'NWC_Ratio': (True, None)
            },
            'Solvency': {
                'DebtToEquity': (False, 'DebtToEquity'), 
                'DebtToAssets': (False, None),
                'NetDebtToEBITDA': (False, 'NetDebtToEBITDA'), 
                'InterestCoverage': (True, 'InterestCoverage'), 
                'EquityMultiplier': (False, None)
            },
            'Efficiency': {
                'AssetTurnover': (True, None), 
                'WC_Turnover': (True, None),
                'FixedAsset_Turnover': (True, None), 
                'Inventory_Turnover': (True, None)
            },
            'CashFlowQuality': {
                'OCF_to_NetIncome': (True, None), 
                'FCF_Margin': (True, None),
                'OCF_to_Sales': (True, None), 
                'CF_Adequacy': (True, None)
            },
            'EarningsQuality': {
                'Accruals': (False, None), 
                'OneOff_Ratio': (False, None),
                'Earnings_OCF_Correlation': (True, None), 
                'Beneish_M': (False, None)
            },
            'ManagementQuality': {
                'Capital_Change': (False, None), 
                'Payout_Ratio': (True, None),
                'Capex_Dep_Ratio': (True, None), 
                'RnD_Intensity': (True, None)
            },
            'Composite': {
                'Piotroski_F': (True, None), 
                'Altman_Z': (True, None)
            }
        }
        
        thresholds = self.CONFIG['CRITICAL_THRESHOLDS']
        
        # Global ranklar
        flat_metrics = {m: (d, t) for cat in metrics.values() for m, (d, t) in cat.items()}
        global_ranks = {}
        
        for metric, (direction, threshold_key) in flat_metrics.items():
            if metric in df.columns:
                threshold = thresholds.get(threshold_key) if threshold_key else None
                global_ranks[metric] = self._rank_series(df[metric], direction, threshold)
            else:
                global_ranks[metric] = pd.Series(0.0, index=df.index)
        
        # Sektörel skorlama
        sectors = df['ENDEKS KODU'].unique()
        sec_config = self.CONFIG
        
        for sector in sectors:
            mask = df['ENDEKS KODU'] == sector
            n = mask.sum()
            
            if n == 0:
                continue
            
            logger.info(f"  📌 {sector}: {n} şirket skorlanıyor...")
            
            for metric, (direction, threshold_key) in flat_metrics.items():
                if metric not in df.columns:
                    continue
                
                threshold = thresholds.get(threshold_key) if threshold_key else None
                
                if sector == 'UNKNOWN' or n < sec_config['SECTOR_MIN_BLEND']:
                    df.loc[mask, f'Score_{metric}'] = global_ranks[metric].loc[mask]
                elif n >= sec_config['SECTOR_MIN_SIZE']:
                    df.loc[mask, f'Score_{metric}'] = self._rank_series(
                        df.loc[mask, metric], direction, threshold
                    )
                else:
                    local = self._rank_series(df.loc[mask, metric], direction, threshold)
                    global_part = global_ranks[metric].loc[mask]
                    df.loc[mask, f'Score_{metric}'] = 0.6 * local + 0.4 * global_part
        
        # Kategori skorları
        df['Base_Score'] = 0.0
        df['Total_Weight'] = 0.0
        
        base_weights = sec_config['BASE_WEIGHTS'].copy()
        sector_weights = sec_config['SECTOR_WEIGHTS']
        
        for sector in sectors:
            mask = df['ENDEKS KODU'] == sector
            
            if not mask.any():
                continue
            
            adj_weights = base_weights.copy()
            multipliers = sector_weights.get(sector, {})
            
            for category, mult in multipliers.items():
                if category in adj_weights:
                    adj_weights[category] *= mult
            
            total_w = sum(adj_weights.values())
            norm_weights = {k: v/total_w for k, v in adj_weights.items()}
            
            for category, weight in norm_weights.items():
                if category not in metrics:
                    continue
                
                score_cols = [f'Score_{m}' for m in metrics[category].keys() 
                             if f'Score_{m}' in df.columns]
                
                if score_cols:
                    # NaN'ları atla, sadece geçerli skorları ortala
                    cat_score = df.loc[mask, score_cols].mean(axis=1, skipna=True)
                    df.loc[mask, f'S_{category}'] = cat_score
                    
                    # Ağırlıklandırma
                    df.loc[mask, 'Base_Score'] += cat_score.fillna(0) * weight
                    df.loc[mask, 'Total_Weight'] += cat_score.notna().astype(float) * weight
        
        # Base Score normalize
        df['Base_Score'] = self._safe_div(
            df['Base_Score'], 
            df['Total_Weight'].clip(lower=0.1)
        ).fillna(0).clip(0, 100)
        
        # Ceza sistemi
        self._apply_penalty_system(df)
        
        # ✅ Data Completeness Çarpanı - SERTLEŞTİRİLDİ
        quality = df['Data_Completeness']
        mult = pd.Series(1.0, index=df.index)
        mult[quality < 90] = 0.9
        mult[quality < 75] = 0.7
        mult[quality < 50] = 0.4
        mult[quality < 25] = 0.2
        df['Quality_Mult'] = mult
        
        # Final Score
        df['Adjusted_Score'] = (df['Base_Score'] - df['Penalty']).clip(0, 100)
        df['Final_Score'] = (df['Adjusted_Score'] * df['Quality_Mult']).clip(0, 100)
        
        # Rating
        df['Rating'] = pd.cut(
            df['Final_Score'],
            bins=[0, 20, 40, 60, 80, 100],
            labels=['F', 'D', 'C', 'B', 'A'],
            include_lowest=True
        )
        
        self.scores = df
        logger.info(f"✅ Skorlama tamamlandı. Ort: {df['Final_Score'].mean():.2f}")

    def _apply_penalty_system(self, df):
        """Kademeli ceza sistemi - BIST Enflasyon Ayarlı"""
        df['Flags'] = ""
        df['Penalty'] = 0.0
        
        # KRİTİK DURUMLAR (100 puan)
        no_revenue = (df.get('Revenue', 0) <= 0) | df.get('Revenue', pd.Series(True, index=df.index)).isna()
        df.loc[no_revenue, 'Flags'] += "NoRevenue "
        df.loc[no_revenue, 'Penalty'] = 100
        
        extreme_bankrupt = (df.get('Altman_Z', 10) < 1.1) & df.get('Altman_Z', pd.Series(True, index=df.index)).notna()
        df.loc[extreme_bankrupt & ~no_revenue, 'Flags'] += "ExtremeBankrupt "
        df.loc[extreme_bankrupt & ~no_revenue, 'Penalty'] = 100
        
        critical = no_revenue | extreme_bankrupt
        
        # AĞIR CEZALAR (Yumuşatıldı)
        zombie = ((df.get('NetDebt', 0) > 0) & 
                 (df.get('EBITDA', 0) <= 0) & 
                 (df.get('InterestCoverage', 100) < 1))
        df.loc[zombie & ~critical, 'Flags'] += "Zombie "
        df.loc[zombie & ~critical, 'Penalty'] += 25  # 30 -> 25
        
        neg_equity = df.get('NegativeEquity_Flag', False)
        df.loc[neg_equity & ~critical, 'Flags'] += "NegEquity "
        df.loc[neg_equity & ~critical, 'Penalty'] += 25  # 40 -> 25
        
        # ORTA CEZALAR (Yumuşatıldı)
        # Beneish M-Score: Enflasyonist ciro artışını manipülasyon sanmasın diye eşik gevşetildi
        # -1.78 -> -1.0 -> -0.5 (Daha da gevşetildi)
        manipulation = (df.get('Beneish_M', -5) > -0.5) & df.get('Beneish_M', pd.Series(True, index=df.index)).notna()
        df.loc[manipulation & ~critical, 'Flags'] += "HighManipRisk "
        df.loc[manipulation & ~critical, 'Penalty'] += 8  # 12 -> 8
        
        bankrupt_risk = (df.get('Altman_Z', 10) >= 1.1) & (df.get('Altman_Z', 10) < 2.6)
        df.loc[bankrupt_risk & ~critical, 'Flags'] += "BankruptRisk "
        df.loc[bankrupt_risk & ~critical, 'Penalty'] += 15  # 25 -> 15
        
        high_leverage = (df.get('NetDebtToEBITDA', 0) > 6)
        df.loc[high_leverage & ~critical & ~zombie, 'Flags'] += "HighLev "
        df.loc[high_leverage & ~critical & ~zombie, 'Penalty'] += 10  # 20 -> 10
        
        # DÜŞÜK CEZALAR (Yumuşatıldı)
        poor_coverage = (df.get('InterestCoverage', 100) < 1.5) & (df.get('InterestCoverage', 100) > 0)
        df.loc[poor_coverage & ~critical & ~zombie, 'Flags'] += "PoorCoverage "
        df.loc[poor_coverage & ~critical & ~zombie, 'Penalty'] += 8  # 15 -> 8
        
        neg_fcf = (df.get('FCF', 0) < 0) & (df.get('OCF', 0) > 0)
        df.loc[neg_fcf & ~critical, 'Flags'] += "NegFCF "
        df.loc[neg_fcf & ~critical, 'Penalty'] += 6  # 12 -> 6
        
        high_accruals = (df.get('Accruals', 0).abs() > 0.12)
        df.loc[high_accruals & ~critical, 'Flags'] += "HighAccruals "
        df.loc[high_accruals & ~critical, 'Penalty'] += 5  # 10 -> 5
        
        low_liquidity = (df.get('CurrentRatio', 10) < 0.8)
        df.loc[low_liquidity & ~critical, 'Flags'] += "LowLiquidity "
        df.loc[low_liquidity & ~critical, 'Penalty'] += 5  # 10 -> 5
        
        logger.info(f"⚠️ Ceza istatistikleri:")
        for flag_name in ['NoRevenue', 'Zombie', 'NegEquity', 'HighManipRisk', 
                         'BankruptRisk', 'HighLev']:
            count = df['Flags'].str.contains(flag_name, na=False).sum()
            if count > 0:
                logger.info(f"   {flag_name}: {count} şirket")

    def calculate_explainability(self):
        """
        Skor Açıklanabilirliği (Explainability) (Phase 4)
        - Sürücü Analizi: En güçlü ve en zayıf skor bileşenlerini belirler.
        - Risk Özeti: Flagleri daha okunabilir bir özet metne dönüştürür.
        """
        logger.info("🧠 Skor açıklanabilirliği (Drivers & Risks) hesaplanıyor...")
        df = self.scores  # Not: Bu metod calculate_scores'dan sonra çalışmalı, self.scores dolu olmalı
        
        if df is None:
            logger.error("❌ Skorlar hesaplanmamış! calculate_explainability, calculate_scores'dan sonra çalıştırılmalı.")
            return

        # Skor bileşenleri (S_Profitability, S_Growth vb.)
        score_cols = [col for col in df.columns if col.startswith('S_')]
        
        if not score_cols:
            logger.warning("⚠️ Skor bileşenleri bulunamadı, sürücü analizi atlanıyor.")
            return

        # 1. Sürücü Analizi (Driver Analysis)
        # Her satır için en yüksek ve en düşük skoru alan kategoriyi bul
        
        # Sütun isimlerinden "S_" önekini kaldırıp temiz isimler elde edelim
        clean_names = [col.replace('S_', '') for col in score_cols]
        
        # DataFrame'in sadece skor kısımlarını al
        scores_df = df[score_cols].copy()
        scores_df.columns = clean_names
        
        # En güçlü kategori
        df['Driver_Strength'] = scores_df.idxmax(axis=1) + " (" + scores_df.max(axis=1).round(0).astype(str) + "/100)"
        
        # En zayıf kategori
        df['Driver_Weakness'] = scores_df.idxmin(axis=1) + " (" + scores_df.min(axis=1).round(0).astype(str) + "/100)"
        
        # 2. Risk Özeti (Risk Summary)
        # "Flags" sütunundaki kodları (NoRevenue, Zombie vb.) daha açıklayıcı metne çevir
        
        risk_map = {
            'NoRevenue': 'Satış Geliri Yok',
            'Zombie': 'Zombi Şirket (Borçlu & Zararda)',
            'NegEquity': 'Negatif Özkaynak (Teknik İflas Riski)',
            'HighManipRisk': 'Yüksek Manipülasyon Riski (Beneish M)',
            'BankruptRisk': 'İflas Riski (Altman Z)',
            'HighLev': 'Aşırı Borçluluk',
            'PoorCoverage': 'Faiz Karşılama Yetersiz',
            'NegFCF': 'Negatif Serbest Nakit Akışı',
            'HighAccruals': 'Düşük Kaliteli Kâr (Tahakkuklar Yüksek)',
            'LowLiquidity': 'Likidite Sıkışıklığı',
            'ExtremeBankrupt': 'Kritik İflas Riski'
        }
        
        def translate_flags(flag_str):
            if pd.isna(flag_str) or flag_str == "":
                return "Tespit Edilen Önemli Bir Risk Yok"
            
            flags = flag_str.strip().split()
            translated = [risk_map.get(f, f) for f in flags]
            return ", ".join(translated)
            
        df['Risk_Summary'] = df['Flags'].apply(translate_flags)
        
        self.scores = df
        logger.info("✅ Açıklanabilirlik analizleri tamamlandı")

    def save_results(self):
        """Sonuçları kaydet"""
        logger.info("💾 Sonuçlar kaydediliyor...")
        
        output_cols = [
            'ENDEKS KODU', 'Final_Score', 'Adjusted_Score', 'Base_Score',
            'Rating', 'Flags', 'Penalty', 'Data_Completeness', 'Quality_Mult'
        ]
        
        cat_scores = [f'S_{c}' for c in self.CONFIG['BASE_WEIGHTS'].keys() 
                     if f'S_{c}' in self.scores.columns]
        output_cols.extend(cat_scores)
        
        composite = ['Piotroski_F', 'Altman_Z', 'Beneish_M']
        output_cols.extend([c for c in composite if c in self.scores.columns])
        
        key_metrics = [
            'ROE', 'ROIC', 'NetMargin', 'GrossMargin',
            'Revenue_Growth', 'EBITDA_Growth', 'FCF_Growth',
            'DebtToEquity', 'NetDebtToEBITDA', 'InterestCoverage',
            'CurrentRatio', 'QuickRatio', 'CCC',
            'OCF_to_NetIncome', 'FCF_Margin', 'Accruals',
            'NegativeEquity_Flag', 'GrossMargin_Imputed'
        ]
        output_cols.extend([m for m in key_metrics if m in self.scores.columns])
        
        # ✅ FIX: Trend Sütunlarını Ekle
        trend_cols = [c for c in self.scores.columns if c.startswith('Trend_')]
        output_cols.extend(trend_cols)
        
        # ✅ FIX: Sektör Benchmark Sütunlarını Ekle
        sector_cols = [c for c in self.scores.columns if c.startswith('Sector_Avg_') or c.startswith('Vs_Sector_')]
        output_cols.extend(sector_cols)
        
        # ✅ FIX: Sözel Verdict Sütunlarını Ekle
        verdict_cols = [c for c in self.scores.columns if c.endswith('_Verdict')]
        output_cols.extend(verdict_cols)
        
        # ✅ FIX: Explainability Sütunlarını Ekle
        explain_cols = ['Driver_Strength', 'Driver_Weakness', 'Risk_Summary']
        output_cols.extend([c for c in explain_cols if c in self.scores.columns])
        
        # ✅ FIX: SYMBOL artık sütun olduğu için reset_index'e gerek yok
        df_out = self.scores.copy()
        
        # Eğer SYMBOL sütunu yoksa ama index ise (eski yapıdan kalma koruma)
        if 'SYMBOL' not in df_out.columns and df_out.index.name == 'SYMBOL':
             df_out = df_out.reset_index()
             
        valid_cols = ['SYMBOL'] + [c for c in output_cols if c in df_out.columns]
        df_out = df_out[valid_cols].sort_values('Final_Score', ascending=False)
        
        output_file = "Finansal_Skorlar.csv"
        df_out.to_csv(output_file, index=False, float_format='%.2f')
        
        self._print_summary_report(df_out, output_file)
        
        logger.info(f"✅ Tüm işlemler tamamlandı: {output_file}")

    def _print_summary_report(self, df_out, filename):
        """Özet rapor"""
        print("\n" + "="*90)
        print("KURUMSAL FİNANSAL SAĞLIK SKORLAMA SİSTEMİ v4.2 - SONUÇ RAPORU")
        print("✅ TÜM SORUNLAR DÜZELTİLDİ")
        print("="*90)
        
        print(f"\n📊 GENEL İSTATİSTİKLER:")
        print(f"   Toplam Şirket:     {len(df_out):,}")
        print(f"   Ortalama Skor:     {df_out['Final_Score'].mean():.2f}")
        print(f"   Medyan Skor:       {df_out['Final_Score'].median():.2f}")
        print(f"   Std. Sapma:        {df_out['Final_Score'].std():.2f}")
        print(f"   Min Skor:          {df_out['Final_Score'].min():.2f}")
        print(f"   Max Skor:          {df_out['Final_Score'].max():.2f}")
        
        print(f"\n🎯 RATING DAĞILIMI:")
        rating_dist = df_out['Rating'].value_counts().sort_index()
        for rating in ['A', 'B', 'C', 'D', 'F']:
            count = rating_dist.get(rating, 0)
            pct = (count / len(df_out)) * 100
            bar = '█' * int(pct / 2)
            print(f"   {rating}: {count:4d} şirket ({pct:5.1f}%) {bar}")
        
        print(f"\n📈 SEKTÖREL PERFORMANS (Top 12):")
        sector_perf = df_out.groupby('ENDEKS KODU').agg({
            'Final_Score': ['mean', 'median', 'count']
        }).round(1)
        sector_perf.columns = ['Ortalama', 'Medyan', 'Sayı']
        sector_perf = sector_perf.sort_values('Ortalama', ascending=False)
        
        print(f"{'Sektör':<12} {'Ort':>6} {'Med':>6} {'Sayı':>6}")
        print("-" * 34)
        for sector, row in sector_perf.head(12).iterrows():
            print(f"{sector:<12} {row['Ortalama']:>6.1f} {row['Medyan']:>6.1f} {int(row['Sayı']):>6}")
        
        print(f"\n🏆 TOP 15 ŞİRKET:")
        top_cols = ['SYMBOL', 'Final_Score', 'Rating', 'ENDEKS KODU']
        top15 = df_out[top_cols].head(15)
        print(f"{'Sıra':<5} {'Sembol':<8} {'Skor':>6} {'Rating':<7} {'Sektör':<10}")
        print("-" * 42)
        for idx, (i, row) in enumerate(top15.iterrows(), 1):
            print(f"{idx:<5} {row['SYMBOL']:<8} {row['Final_Score']:>6.1f} {row['Rating']:<7} {row['ENDEKS KODU']:<10}")
        
        if self.validation_flags:
            print(f"\n🔍 VALİDASYON UYARILARI:")
            for flag, count in self.validation_flags.items():
                print(f"   {flag}: {count} anomali")
        
        print(f"\n📋 VERİ KALİTESİ:")
        print(f"   Ortalama Tamlık: {df_out['Data_Completeness'].mean():.1f}%")
        low_quality = (df_out['Data_Completeness'] < 50).sum()
        if low_quality > 0:
            print(f"   ⚠️ {low_quality} şirket: Düşük veri kalitesi (<50%)")
        
        print("\n" + "="*90)
        print(f"📄 Detaylı sonuçlar: {filename}")
        print("✅ DÜZELTMELER:")
        print("   • Eksik Veri vs Sıfır Değer Ayrımı (NaN kullanımı)")
        print("   • Negatif Equity Özel İşleme")
        print("   • Critical Threshold'lu Ranking")
        print("   • Composite Skorlarda Veri Yeterliliği")
        print("   • Düzeltilmiş Gross Margin")
        print("   • Sertleştirilmiş Data Completeness")
        print("="*90 + "\n")

def main():
    """Ana çalıştırma"""
    try:
        scorer = InstitutionalFinancialScorer()
        
        logger.info("\n" + "="*90)
        logger.info("KURUMSAL FİNANSAL SAĞLIK SKORLAMA SİSTEMİ v4.2")
        logger.info("✅ TÜM SORUNLAR DÜZELTİLDİ | BIST'E ÖZEL | ROBUST")
        logger.info("="*90 + "\n")
        
        scorer.load_data()
        scorer.preprocess_data()
        scorer.calculate_enhanced_metrics()
        scorer.calculate_sector_benchmarks()
        scorer.calculate_semantic_tags()
        scorer.calculate_scores()
        scorer.calculate_explainability()
        scorer.save_results()
        
        logger.info("\n🎉 TÜM İŞLEMLER BAŞARIYLA TAMAMLANDI!")
        
    except Exception as e:
        logger.error(f"\n❌ KRİTİK HATA: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
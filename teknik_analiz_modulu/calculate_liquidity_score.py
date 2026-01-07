import pandas as pd
import numpy as np
import re

# --- CONFIGURATION (Merkezi Ayarlar) ---
CONFIG = {
    'MIN_TURNOVER_THRESHOLD': 100_000,  # Min daily volume in TL to be considered
    'MIN_DATA_ROWS': 20,                # Min rows required for a symbol
    'ROLLING_WINDOW': 20,               # Rolling window size
    'MIN_PERIODS': 10,                  # Min periods for rolling calculation
    'WINSORIZE_LIMITS': (0.01, 0.99),   # Lower and Upper quantiles
    'MIN_VALID_FOR_RANKING': 20,        # Min valid symbols needed to produce relative score
    'MAX_DAILY_RETURN': 0.50            # Max daily return (50%) to filter out corporate actions/errors
}

def clean_string(s):
    """Normalize strings: strip whitespace and uppercase."""
    if isinstance(s, str):
        return s.strip().upper()
    return s

def winsorize_series(s, lower_quantile=0.01, upper_quantile=0.99, min_count=10):
    """
    Clips values at the given quantiles to reduce the effect of outliers.
    Safe-guarded against small sample sizes.
    """
    if s.empty:
        return s
    
    no_na = s.dropna()
    if no_na.size < min_count:
        return s
        
    lower = no_na.quantile(lower_quantile)
    upper = no_na.quantile(upper_quantile)
    
    return s.clip(lower=lower, upper=upper)

def load_and_process_financials(file_path):
    """
    Loads financial data with robust column detection (pd.to_datetime) and UPPERCASE normalization.
    """
    try:
        print(f"Loading financials from {file_path}...")
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        
        # 1. Normalize Columns (STRIP + UPPERCASE)
        # This fixes case-sensitivity issues (e.g., Financial_Item vs FINANCIAL_ITEM)
        df.columns = [str(c).strip().upper() for c in df.columns]
        
        # 2. Detect Date Column Robustly
        date_map = {}
        for c in df.columns:
            if c in ['SYMBOL', 'FINANCIAL_ITEM_NAME_TR', 'FINANCIAL_ITEM_CODE', 'FINANCIAL_ITEM_NAME_EN']:
                continue
            try:
                # Try parsing
                dt = pd.to_datetime(c, errors='coerce') 
                if pd.notna(dt):
                    date_map[c] = dt
            except:
                pass
        
        if not date_map:
            print("No date columns found in financials.")
            return None
            
        # Select the latest date column
        last_col = max(date_map, key=date_map.get)
        print(f"Using financial data from period: {last_col} (Parsed: {date_map[last_col].date()})")
        
        # 3. Normalize Content
        if 'FINANCIAL_ITEM_NAME_TR' not in df.columns or 'SYMBOL' not in df.columns:
            print(f"Missing required columns. Found: {df.columns.tolist()}")
            return None
            
        df['FINANCIAL_ITEM_NAME_TR'] = df['FINANCIAL_ITEM_NAME_TR'].apply(clean_string)
        df['SYMBOL'] = df['SYMBOL'].apply(clean_string)
        
        # 4. Filter Items
        target_items = [
            'DÖNEN VARLIKLAR', 
            'KISA VADELI YÜKÜMLÜLÜKLER',
            'ÖDENMIŞ SERMAYE',
            'NAKIT VE NAKIT BENZERLERI'
        ]
        
        df_filtered = df[df['FINANCIAL_ITEM_NAME_TR'].isin(target_items)].copy()
        
        # Pivot
        df_pivot = df_filtered.pivot(index='SYMBOL', columns='FINANCIAL_ITEM_NAME_TR', values=last_col)
        
        # 5. Calculate Ratios
        df_pivot.columns = [str(c).strip().upper() for c in df_pivot.columns]
        
        current_assets = df_pivot.get('DÖNEN VARLIKLAR')
        short_liab = df_pivot.get('KISA VADELI YÜKÜMLÜLÜKLER')
        paid_cap = df_pivot.get('ÖDENMIŞ SERMAYE')
        
        if current_assets is not None and short_liab is not None:
            df_pivot['current_ratio'] = current_assets / short_liab.replace(0, np.nan)
        else:
            df_pivot['current_ratio'] = np.nan
            
        if paid_cap is not None:
            df_pivot['paid_capital'] = paid_cap
        else:
            df_pivot['paid_capital'] = np.nan

        return df_pivot[['current_ratio', 'paid_capital']]

    except Exception as e:
        print(f"Error processing financials: {e}")
        return None

def compute_metrics(df):
    """
    Computes rolling metrics for a single symbol.
    Uses CONFIG constants.
    """
    # 1. Turnover
    df['turnover'] = df['close'] * df['volume']
    
    # 2. Dynamic Epsilon for Amihud
    turnover_median = df['turnover'].median(skipna=True)
    if pd.isna(turnover_median) or turnover_median == 0:
        eps = 1.0
    else:
        eps = max(1.0, turnover_median * 1e-5)
    
    # 3. Abs Return with Corporate Action Filter
    # Filter out extreme returns (likely splits/dividends/errors)
    pct_change = df['close'].pct_change()
    
    # Mask values where abs(return) > MAX_DAILY_RETURN (e.g. 50%)
    valid_returns = pct_change.where(pct_change.abs() < CONFIG['MAX_DAILY_RETURN'], np.nan)
    
    df['abs_return'] = valid_returns.abs()
    
    df['amihud_raw'] = df['abs_return'] / (df['turnover'] + eps)
    
    # 4. Rolling Calculations
    win = CONFIG['ROLLING_WINDOW']
    min_p = CONFIG['MIN_PERIODS']
    
    df['avg_turnover'] = df['turnover'].rolling(window=win, min_periods=min_p).mean()
    
    # Use 1e6 multiplier for Amihud readability
    df['avg_amihud'] = (df['amihud_raw'].rolling(window=win, min_periods=min_p).mean()) * 1e6
    
    # Volume Stability (CV)
    vol_mean = df['volume'].rolling(window=win, min_periods=min_p).mean()
    vol_std = df['volume'].rolling(window=win, min_periods=min_p).std()
    df['vol_cv'] = vol_std / vol_mean.replace(0, np.nan)
    
    return df

def score_cross_sectional(df_latest, fin_df=None):
    """
    Applies Winsorization + Percentile Ranking.
    Includes Financial Data (Market Cap) if fin_df is provided.
    Handles cases where Market Cap is missing (e.g. Indices) by redistributing weights.
    """
    df = df_latest.copy()

    # Merge Financials EARLY if provided
    if fin_df is not None:
        print("Merging financials for scoring...")
        df = df.merge(fin_df, left_on='symbol', right_index=True, how='left')
        
        # Calculate Market Cap (Paid Capital * Close)
        if 'paid_capital' in df.columns and 'close' in df.columns:
            df['market_cap'] = df['paid_capital'] * df['close']
        else:
            df['market_cap'] = np.nan
    else:
        df['market_cap'] = np.nan
    
    # Filter valid
    valid_mask = df['valid_for_scoring'] == True
    valid_count = valid_mask.sum()
    
    # Initialize scores
    df['score_turnover'] = np.nan
    df['score_amihud'] = np.nan
    df['score_stability'] = np.nan
    df['score_mcap'] = np.nan
    df['liquidity_score'] = np.nan
    
    if valid_count < CONFIG['MIN_VALID_FOR_RANKING']:
        print(f"Not enough valid data points for ranking. Found {valid_count}, need {CONFIG['MIN_VALID_FOR_RANKING']}.")
        return df
    
    print(f"Ranking {valid_count} valid symbols...")
    
    # --- Winsorization ---
    low_q, high_q = CONFIG['WINSORIZE_LIMITS']
    
    # Create temporary winsorized series for ranking
    w_turnover = winsorize_series(df.loc[valid_mask, 'avg_turnover'], low_q, high_q)
    w_amihud = winsorize_series(df.loc[valid_mask, 'avg_amihud'], low_q, high_q)
    w_cv = winsorize_series(df.loc[valid_mask, 'vol_cv'], low_q, high_q)
    
    # Winsorize Market Cap (if available)
    # We check if we have enough market cap data to rank
    has_mcap_data = df.loc[valid_mask, 'market_cap'].notna().sum() > CONFIG['MIN_VALID_FOR_RANKING']
    
    if has_mcap_data:
        w_mcap = winsorize_series(df.loc[valid_mask, 'market_cap'], low_q, high_q)
        # Rank Market Cap: Higher is better
        df.loc[valid_mask, 'score_mcap'] = w_mcap.rank(pct=True) * 100
    else:
        df.loc[valid_mask, 'score_mcap'] = 0.0 # Will be ignored by weight logic
    
    # Fill NaN scores with 0
    df.loc[valid_mask, 'score_mcap'] = df.loc[valid_mask, 'score_mcap'].fillna(0)

    # --- Scoring ---
    
    # 1. Turnover: Higher is better
    df.loc[valid_mask, 'score_turnover'] = w_turnover.rank(pct=True) * 100
    
    # 2. Amihud: Lower is better (Higher Rank -> 1-Rank)
    df.loc[valid_mask, 'score_amihud'] = (1.0 - w_amihud.rank(pct=True)) * 100
    
    # 3. Stability: Lower CV is better
    df.loc[valid_mask, 'score_stability'] = (1.0 - w_cv.rank(pct=True)) * 100
    
    # 4. Composite Score with Dynamic Weights
    # Standard Weights: TO(25%) + AMI(25%) + STAB(20%) + MCAP(30%)
    # No-Financials Weights: TO(35%) + AMI(35%) + STAB(30%) (Sum=100)
    
    # Identify rows that have valid market cap score (using the original market_cap availability)
    # We assume if market_cap is NaN, we use the No-Fin weights.
    has_mcap = df.loc[valid_mask, 'market_cap'].notna()
    
    # Vectorized calculation using numpy where
    s_to = df.loc[valid_mask, 'score_turnover']
    s_ami = df.loc[valid_mask, 'score_amihud']
    s_stab = df.loc[valid_mask, 'score_stability']
    s_mcap = df.loc[valid_mask, 'score_mcap']
    
    score_with_fin = (s_to * 0.25) + (s_ami * 0.25) + (s_stab * 0.20) + (s_mcap * 0.30)
    score_no_fin = (s_to * 0.35) + (s_ami * 0.35) + (s_stab * 0.30)
    
    df.loc[valid_mask, 'liquidity_score'] = np.where(has_mcap, score_with_fin, score_no_fin)
    
    return df

if __name__ == "__main__":
    market_file = '1D_data.csv'
    financial_file = 'finansallar_2024.csv'
    output_file = 'liquidity_score_results.csv'
    
    # --- 1. Load Financials ---
    fin_df = load_and_process_financials(financial_file)
    if fin_df is not None:
        print(f"Loaded financials for {len(fin_df)} symbols.")
    
    # --- 2. Load Market Data ---
    print(f"Loading market data from {market_file}...")
    try:
        df_market = pd.read_csv(market_file)
        df_market.columns = [c.strip().lower() for c in df_market.columns]
        df_market['symbol'] = df_market['symbol'].astype(str).str.strip().str.upper()
        
        if 'date' in df_market.columns:
            df_market['date'] = pd.to_datetime(df_market['date'])
            df_market.sort_values(by=['symbol', 'date'], inplace=True)
            
        # Get all unique symbols from market data
        all_symbols = df_market['symbol'].unique()
        print(f"Total symbols in market data: {len(all_symbols)}")
        
        # --- 3. Compute Metrics ---
        latest_snapshots = []
        prev_snapshots = [] # Store T-5 state
        processed_symbols = set()
        
        for symbol, group in df_market.groupby('symbol'):
            processed_symbols.add(symbol)
            
            # Init reason for potential invalidity
            exclusion_reason = "Bilinmiyor"
            
            # Check data length
            if len(group) < CONFIG['MIN_DATA_ROWS']:
                exclusion_reason = "Yetersiz Veri (Kısa Geçmiş)"
                # Add a placeholder row
                latest_snapshots.append({
                    'symbol': symbol,
                    'liquidity_label': exclusion_reason,
                    'valid_for_scoring': False,
                    # Add last available info if possible
                    'date': group['date'].iloc[-1] if not group.empty else None,
                    'close': group['close'].iloc[-1] if not group.empty else None
                })
                continue
                
            # Compute rolling
            processed_group = compute_metrics(group.copy())
            
            # --- T-0 Snapshot (Latest) ---
            # Smoothing: Median of last 3 days
            last_rows = processed_group.tail(3)
            
            if len(last_rows) > 0:
                last_state = last_rows.iloc[-1].to_dict() 
                metric_cols = ['avg_turnover', 'avg_amihud', 'vol_cv']
                medians = last_rows[metric_cols].median()
                for m in metric_cols:
                    last_state[m] = medians[m]
                
                avg_to = float(last_state.get('avg_turnover', 0))
                is_valid = True
                
                if not (pd.notnull([last_state[m] for m in metric_cols]).all() and 
                        np.isfinite([last_state[m] for m in metric_cols]).all()):
                    is_valid = False
                    last_state['liquidity_label'] = "Yetersiz Veri (NaN/Inf)"
                elif avg_to <= CONFIG['MIN_TURNOVER_THRESHOLD']:
                    is_valid = False
                    last_state['liquidity_label'] = "Düşük Hacim (<100K TL)"
                
                last_state['valid_for_scoring'] = is_valid
                latest_snapshots.append(last_state)
            else:
                latest_snapshots.append({
                    'symbol': symbol,
                    'liquidity_label': "Yetersiz Veri (Snapshot Alınamadı)",
                    'valid_for_scoring': False
                })

            # --- T-5 Snapshot (Previous Week) ---
            # We need at least 5 days history to get T-5
            if len(processed_group) > 5:
                # Get the row 5 days ago (iloc[-6] is 5th from last if -1 is last)
                # Correction: If length is 6, indices are 0..5. -1 is 5. -6 is 0. Correct.
                # Use a small window around T-5 for smoothing too? Let's just take the single point for simplicity first, 
                # or better, calculate median of T-5, T-6, T-7.
                # Let's keep it simple: take single row at T-5.
                prev_row = processed_group.iloc[-6]
                prev_state = prev_row.to_dict()
                
                # Check validity for T-5 (using same logic)
                # We assume if T-0 is valid, T-5 is likely valid or we just score it raw.
                # We need 'valid_for_scoring' flag for the ranking function to work.
                
                metric_cols = ['avg_turnover', 'avg_amihud', 'vol_cv']
                is_valid_prev = True
                if not (pd.notnull([prev_state.get(m) for m in metric_cols]).all() and 
                        np.isfinite([prev_state.get(m) for m in metric_cols]).all()):
                    is_valid_prev = False
                elif float(prev_state.get('avg_turnover', 0)) <= CONFIG['MIN_TURNOVER_THRESHOLD']:
                    is_valid_prev = False
                
                prev_state['valid_for_scoring'] = is_valid_prev
                prev_snapshots.append(prev_state)
            
        if not latest_snapshots:
            print("No valid market data found.")
        else:
            df_latest = pd.DataFrame(latest_snapshots)
            print(f"Computed metrics for {len(df_latest)} symbols (T-0).")
            
            # --- 4. Score T-0 ---
            df_scored = score_cross_sectional(df_latest, fin_df=fin_df)

            # --- 5. Score T-5 (if available) ---
            if prev_snapshots:
                df_prev = pd.DataFrame(prev_snapshots)
                print(f"Computed metrics for {len(df_prev)} symbols (T-5).")
                df_prev_scored = score_cross_sectional(df_prev, fin_df=fin_df)
                
                # Keep only symbol and score to merge
                prev_scores = df_prev_scored[['symbol', 'liquidity_score']].rename(
                    columns={'liquidity_score': 'prev_liquidity_score'}
                )
                
                # Merge into main df
                df_scored = df_scored.merge(prev_scores, on='symbol', how='left')
                
                # Calculate Delta
                df_scored['liquidity_score_delta'] = df_scored['liquidity_score'] - df_scored['prev_liquidity_score']
                # Fill NaN deltas (new listings etc) with 0
                df_scored['liquidity_score_delta'] = df_scored['liquidity_score_delta'].fillna(0)
            else:
                df_scored['liquidity_score_delta'] = 0.0
            
            # --- 6. Output ---
            conditions = [
                df_scored['liquidity_score'] >= 80,
                (df_scored['liquidity_score'] >= 60) & (df_scored['liquidity_score'] < 80),
                (df_scored['liquidity_score'] >= 40) & (df_scored['liquidity_score'] < 60),
                df_scored['liquidity_score'] < 40
            ]
            choices = ['Çok Yüksek', 'Yüksek', 'Orta', 'Düşük/Sığ']
            
            # Only apply label if valid_for_scoring is True (preserve exclusion reasons)
            df_scored.loc[df_scored['valid_for_scoring'] == True, 'liquidity_label'] = np.select(
                conditions, choices, default='Hata'
            )[df_scored['valid_for_scoring'] == True]
            
            cols = [
                'symbol', 'date', 'close', 
                'liquidity_score', 'liquidity_score_delta', 'liquidity_label',
                'avg_turnover', 'avg_amihud', 'vol_cv',
                'current_ratio', 'paid_capital',
                'score_turnover', 'score_amihud'
            ]
            final_cols = [c for c in cols if c in df_scored.columns]
            final_df = df_scored[final_cols].sort_values(by=['liquidity_score', 'avg_turnover'], ascending=[False, False])
            
            print("\n--- SANITY CHECK: Top 5 ---")
            print(final_df.head(5).to_string(index=False))
            
            print("\n--- SANITY CHECK: Bottom 5 (Included Excluded) ---")
            print(final_df.tail(5).to_string(index=False))
            
            print(f"\nTotal Rows in Output: {len(final_df)}")
            final_df.to_csv(output_file, index=False)
            print(f"\nSaved v6 results to: {output_file}")
            
    except Exception as e:
        print(f"Critical error: {e}")
        import traceback
        traceback.print_exc()
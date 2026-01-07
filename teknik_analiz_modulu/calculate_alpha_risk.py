import pandas as pd
import numpy as np

def compute_atr(df, period=14):
    """
    Computes Average True Range (ATR).
    """
    high = df['high']
    low = df['low']
    close = df['close']
    prev_close = close.shift(1)
    
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    
    return atr

def calculate_alpha_risk(input_file='1D_data.csv', output_file='alpha_risk_results.csv'):
    print(f"📊 Loading market data from {input_file}...")
    try:
        df = pd.read_csv(input_file)
        # Standardize columns
        df.columns = [c.lower().strip() for c in df.columns]
        if 'symbol' in df.columns:
            df['symbol'] = df['symbol'].astype(str).str.strip().str.upper()
        
        # Ensure date sorting
        df['date'] = pd.to_datetime(df['date'])
        df.sort_values(by=['symbol', 'date'], inplace=True)
        
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return

    # 1. Isolate Benchmark (XU100)
    benchmark_symbol = 'XU100'
    df_bench = df[df['symbol'] == benchmark_symbol].copy()
    
    if df_bench.empty:
        print(f"⚠️ Benchmark '{benchmark_symbol}' not found in data! Alpha calculations will be skipped.")
        has_benchmark = False
    else:
        print(f"✅ Benchmark '{benchmark_symbol}' found. Calculating relative performance.")
        has_benchmark = True
        # Calculate Benchmark Returns
        df_bench.set_index('date', inplace=True)
        bench_ret_1w = df_bench['close'].pct_change(periods=5)
        bench_ret_1m = df_bench['close'].pct_change(periods=20)

    results = []
    
    # 2. Process Each Symbol
    for symbol, group in df.groupby('symbol'):
        if len(group) < 30: # Need enough data for ATR(14) + Lag
            continue
            
        # --- Risk (Volatility) Calculation ---
        group = group.copy()
        group['atr'] = compute_atr(group, period=14)
        
        last_row = group.iloc[-1]
        current_close = last_row['close']
        current_atr = last_row['atr']
        
        # ATR Percentage (Normalized Volatility)
        atr_pct = (current_atr / current_close) * 100 if current_close > 0 else 0
        
        # Stop Loss Suggestion (2xATR Trailing)
        stop_loss_level = current_close - (2 * current_atr)
        
        # --- Alpha (Relative Performance) Calculation ---
        rel_perf_1w = np.nan
        rel_perf_1m = np.nan
        beta_proxy = np.nan # Simplified Beta: Stock Volatility / Market Volatility ratio
        
        if has_benchmark and symbol != benchmark_symbol:
            try:
                # Align dates
                analysis_date = last_row['date']
                
                # Stock Returns
                stock_ret_1w = group['close'].pct_change(periods=5).iloc[-1]
                stock_ret_1m = group['close'].pct_change(periods=20).iloc[-1]
                
                # Benchmark Returns (Lookup by date)
                if analysis_date in df_bench.index:
                    b_ret_1w = bench_ret_1w.loc[analysis_date]
                    b_ret_1m = bench_ret_1m.loc[analysis_date]
                    
                    # Alpha = Stock Return - Benchmark Return
                    rel_perf_1w = (stock_ret_1w - b_ret_1w) * 100
                    rel_perf_1m = (stock_ret_1m - b_ret_1m) * 100
                    
            except Exception as e:
                # Date mismatch or other issue
                pass

        results.append({
            'symbol': symbol,
            'atr_14': current_atr,
            'atr_pct': atr_pct,
            'stop_loss_2atr': stop_loss_level,
            'alpha_1w': rel_perf_1w,
            'alpha_1m': rel_perf_1m
        })

    # 3. Save Results
    if results:
        res_df = pd.DataFrame(results)
        res_df.to_csv(output_file, index=False)
        print(f"✅ Risk & Alpha analysis completed. Saved to {output_file}")
        
        # Quick check
        print("\n--- Sample Results (Top 5 Alpha 1M) ---")
        print(res_df.sort_values(by='alpha_1m', ascending=False).head(5).to_string(index=False))
    else:
        print("❌ No results generated.")

if __name__ == "__main__":
    calculate_alpha_risk()

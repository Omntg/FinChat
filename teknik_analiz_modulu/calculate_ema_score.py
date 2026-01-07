import pandas as pd
import numpy as np

def compute_ema_score_optimized(df,
                                ema_periods=[8,13,21,34,55,89,144,233],
                                sequencing_weight=65,
                                slope_weight=20,
                                spread_weight=10,
                                stability_weight=5,
                                slope_nb=5,
                                slope_cap_pct=1.0,
                                spread_cap_pct=3.0,
                                bars_cap=20):
    # Avoid SettingWithCopy warnings
    df = df.copy()
    
    # --- 1. EMA Calculation (Vectorized by definition in Pandas) ---
    # Calculating all EMAs at once
    for p in ema_periods:
        df[f'ema{p}'] = df['close'].ewm(span=p, adjust=False).mean()

    ema_cols = [f'ema{p}' for p in ema_periods]
    # Extract values as numpy array for fast computation (Rows x EMAs)
    # Shape: (N_rows, 8)
    ema_values = df[ema_cols].values
    n_emas = len(ema_cols)

    # --- 2. Sequencing (Vectorized) ---
    # Old logic: Loop rows, then loop pairs. O(Rows * Pairs)
    # New logic: Loop pairs, compare whole columns. O(Pairs * Rows) but in C-speed.
    
    true_pairs_count = np.zeros(len(df), dtype=int)
    total_pairs = n_emas * (n_emas - 1) // 2

    # Compare column i with column j for all rows at once
    for i in range(n_emas):
        for j in range(i + 1, n_emas):
            # ema_i > ema_j adds 1 (True), else 0
            true_pairs_count += (ema_values[:, i] > ema_values[:, j]).astype(int)

    df['seq_ratio'] = true_pairs_count / total_pairs
    
    # --- 3. Stability (Vectorized) ---
    # Find runs where seq_ratio == 1.0
    is_perfect_seq = (df['seq_ratio'] == 1.0)
    # Group by consecutive changes to count run length
    # This idiom creates a unique ID for each consecutive group of Trues/Falses
    # and cumsum() counts the length within that group.
    df['bars_in_sequence'] = is_perfect_seq.groupby((~is_perfect_seq).cumsum()).cumsum()
    # If the sequence is broken (False), cumsum counts 1,2,3... for the False group too.
    # We must mask those out to 0.
    df['bars_in_sequence'] = df['bars_in_sequence'].where(is_perfect_seq, 0)

    # --- 4. Slope (Vectorized) ---
    # Shift the entire block of EMA columns
    ema_prev_values = df[ema_cols].shift(slope_nb).values
    
    # Calculate % change: (Now - Prev) / Prev * 100
    # Handle division by zero or NaN safely using numpy
    with np.errstate(divide='ignore', invalid='ignore'):
        raw_slopes = (ema_values - ema_prev_values) / ema_prev_values * 100.0
    
    # Replace NaNs/Infs with 0 (e.g., first 5 rows)
    raw_slopes = np.nan_to_num(raw_slopes, nan=0.0, posinf=0.0, neginf=0.0)
    
    # Apply logic: Negative slope counts as 0
    clamped_slopes = np.maximum(raw_slopes, 0.0)
    
    # Weights
    weights = np.array([8,7,6,5,4,3,2,1], dtype=float)
    weights = weights / weights.sum() # Normalize to 1
    
    # Dot product: (Rows x 8) dot (8,) -> (Rows,)
    df['weighted_slope_pct'] = np.dot(clamped_slopes, weights)

    # --- 5. Spread (Vectorized) ---
    # Adjacent spreads: EMA_i vs EMA_{i+1}
    # Create two arrays: Shorts (0..6) and Longs (1..7)
    shorts = ema_values[:, :-1]
    longs  = ema_values[:, 1:]
    
    with np.errstate(divide='ignore', invalid='ignore'):
        spreads_pct = (shorts - longs) / longs * 100.0
    
    spreads_pct = np.nan_to_num(spreads_pct, nan=0.0, posinf=0.0, neginf=0.0)
    
    # Mean across columns (axis=1) gives the average spread per row
    df['avg_spread_pct'] = np.mean(spreads_pct, axis=1)

    # --- 6. Scoring (Vectorized) ---
    # Calculate components
    # Use numpy operations for speed and robustness (avoid .fillna on ndarrays)
    
    # Sequencing
    s_sequencing = df['seq_ratio'].values * sequencing_weight
    s_sequencing = np.nan_to_num(s_sequencing, nan=0.0)
    
    # Slope
    # Use .values to ensure we are in numpy land
    slope_vals = df['weighted_slope_pct'].values
    s_slope = (np.clip(slope_vals, 0, None) / slope_cap_pct * slope_weight)
    s_slope = np.clip(s_slope, 0, slope_weight)
    s_slope = np.nan_to_num(s_slope, nan=0.0)
    
    # Spread
    spread_vals = df['avg_spread_pct'].values
    s_spread = (np.clip(spread_vals, 0, None) / spread_cap_pct * spread_weight)
    s_spread = np.clip(s_spread, 0, spread_weight)
    s_spread = np.nan_to_num(s_spread, nan=0.0)
    
    # Stability
    stability_vals = df['bars_in_sequence'].values
    s_stability = (stability_vals / bars_cap * stability_weight)
    s_stability = np.clip(s_stability, 0, stability_weight)
    s_stability = np.nan_to_num(s_stability, nan=0.0)
    
    # Final Score
    df['ema_score'] = np.clip(s_sequencing + s_slope + s_spread + s_stability, 0, 100)
    
    # --- 7. Delta Calculation (Change over 5 bars) ---
    # FillNA with 0 for the first few bars
    df['ema_score_delta'] = df['ema_score'].diff(periods=5).fillna(0)
    
    # Helper columns for display/debugging
    df['sequencing_score'] = s_sequencing
    df['slope_score'] = s_slope
    df['spread_score'] = s_spread
    df['stability_score'] = s_stability

    # --- 8. Labeling (Vectorized) ---
    conditions = [
        df['ema_score'] >= 80,
        (df['ema_score'] >= 60) & (df['ema_score'] < 80),
        (df['ema_score'] >= 40) & (df['ema_score'] < 60),
        df['ema_score'] < 40
    ]
    choices = ['Güçlü trend', 'Orta güç', 'Zayıf/kararsız', 'Trend yok/ters']
    df['ema_label'] = np.select(conditions, choices, default='NaN')

    # Drop temporary EMA columns to keep DataFrame clean (optional)
    # df.drop(columns=ema_cols, inplace=True)
    
    return df

# Main Execution
if __name__ == "__main__":
    file_path = '1D_data.csv'
    output_file = 'ema_score_results.csv'
    
    try:
        # Load Data
        df = pd.read_csv(file_path)
        
        # Ensure date is sorted (critical for shift/ewm)
        if 'date' in df.columns:
            df.sort_values(by=['symbol', 'date'], inplace=True)
        else:
            # Fallback if no date, though implied by '1D_data'
            pass 
        
        latest_results = []
        
        # Process per symbol
        # Vectorized internal function makes this loop much faster
        # We group by symbol to ensure EMA/Shift doesn't cross symbol boundaries
        for symbol, group in df.groupby('symbol'):
            if len(group) > 20: # Minimum bars check
                res = compute_ema_score_optimized(group)
                latest_results.append(res.iloc[[-1]]) # Take only the last row
            else:
                pass
        
        if not latest_results:
            print("No sufficient data found to calculate scores.")
        else:
            latest_status = pd.concat(latest_results)
            
            # Filter Strong Trends for display
            strong_trends = latest_status[latest_status['ema_score'] >= 80].sort_values(by='ema_score', ascending=False)
            
            print(f"--- Optimized Analysis Result ---")
            print(f"Total Symbols Processed: {len(latest_status)}")
            print(f"Strong Trends Found: {len(strong_trends)}")
            print("\nTop 20 Strong Trends:")
            
            # Display columns
            cols = ['symbol', 'date', 'close', 'ema_score', 'ema_score_delta', 'ema_label', 
                    'sequencing_score', 'slope_score', 'spread_score', 'stability_score']
            
            # Check if columns exist (e.g. if 'date' is missing in source)
            display_cols = [c for c in cols if c in latest_status.columns]
            
            if not strong_trends.empty:
                print(strong_trends[display_cols].head(20).to_string(index=False))
            else:
                print("No strong trends found (Score >= 80).")
                
            latest_status.to_csv(output_file, index=False)
            print(f"\nSaved full results to: {output_file}")
            
    except Exception as e:
        print(f"An error occurred: {e}")

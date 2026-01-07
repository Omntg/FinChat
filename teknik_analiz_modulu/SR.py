import pandas as pd
import numpy as np
import time
from typing import List, Dict

class SupportResistanceCalculator:
    def __init__(self, 
                 prd: int = 10,
                 ppsrc: str = 'High/Low',
                 channel_w: int = 8,
                 minstrength: int = 1,
                 maxnumsr: int = 10,
                 loopback: int = 290):
        self.prd = max(4, min(30, prd))
        self.ppsrc = ppsrc if ppsrc in ['High/Low', 'Close/Open'] else 'High/Low'
        self.channel_w = max(1, min(8, channel_w))
        self.minstrength = max(1, minstrength)
        self.maxnumsr = max(1, min(10, maxnumsr)) - 1
        self.loopback = max(100, min(400, loopback))
    
    def calculate_channels(self, df: pd.DataFrame) -> List[dict]:
        # Expecting standard columns: high, low, close, open
        high_vals = df['high'].values
        low_vals = df['low'].values
        close_vals = df['close'].values
        
        if 'open' in df.columns:
            open_vals = df['open'].values
        else:
            open_vals = close_vals 

        if self.ppsrc == 'High/Low':
            src1 = high_vals
            src2 = low_vals
        else:
            src1 = np.maximum(close_vals, open_vals)
            src2 = np.minimum(close_vals, open_vals)

        total_bars = len(df)
        if total_bars < self.prd * 2 + 1:
            return []

        # Vectorized Pivot Detection
        s1 = pd.Series(src1)
        s2 = pd.Series(src2)
        window_size = 2 * self.prd + 1
        
        roll_max = s1.rolling(window=window_size, center=True).max()
        roll_min = s2.rolling(window=window_size, center=True).min()
        
        is_ph = (s1 == roll_max)
        is_pl = (s2 == roll_min)
        
        current_bar = total_bars - 1
        min_valid_index = current_bar - self.loopback
        max_valid_index = current_bar - self.prd 
        
        ph_indices = np.where(is_ph)[0]
        pl_indices = np.where(is_pl)[0]
        
        ph_indices = ph_indices[(ph_indices >= min_valid_index) & (ph_indices <= max_valid_index)]
        pl_indices = pl_indices[(pl_indices >= min_valid_index) & (pl_indices <= max_valid_index)]
        
        pivot_struct = []
        for idx in ph_indices:
            pivot_struct.append({'idx': idx, 'val': src1[idx]})
        for idx in pl_indices:
            pivot_struct.append({'idx': idx, 'val': src2[idx]})
            
        pivot_struct.sort(key=lambda x: x['idx'], reverse=True)
        pivotvals = [p['val'] for p in pivot_struct]
        
        if not pivotvals:
            return []

        # Channel Calculation
        lb_300_start = max(0, total_bars - 300)
        prdhighest = np.max(high_vals[lb_300_start:])
        prdlowest = np.min(low_vals[lb_300_start:])
        cwidth = (prdhighest - prdlowest) * self.channel_w / 100
        
        supres = [] 
        n_pivots = len(pivotvals)
        
        for x in range(n_pivots):
            lo = pivotvals[x]
            hi = lo
            numpp = 0
            for y in range(n_pivots):
                cpp = pivotvals[y]
                wdth = hi - cpp if cpp <= hi else cpp - lo
                if wdth <= cwidth:
                    if cpp <= hi:
                        lo = min(lo, cpp)
                    else:
                        hi = max(hi, cpp)
                    numpp += 20
            supres.append([numpp, hi, lo])
            
        # Strength Calculation
        hist_start = max(0, total_bars - self.loopback)
        hist_end = total_bars
        win_high = high_vals[hist_start:hist_end]
        win_low = low_vals[hist_start:hist_end]
        
        supres_arr = np.array(supres)
        wh = win_high.reshape(1, -1)
        wl = win_low.reshape(1, -1)
        chs_hi = supres_arr[:, 1].reshape(-1, 1)
        chs_lo = supres_arr[:, 2].reshape(-1, 1)
        
        matches_h = (wh <= chs_hi) & (wh >= chs_lo)
        matches_l = (wl <= chs_hi) & (wl >= chs_lo)
        total_matches = np.sum(matches_h | matches_l, axis=1)
        
        supres_arr[:, 0] += total_matches
        supres_list = supres_arr.tolist()
        
        suportresistance = [] 
        channels_found = 0
        limit = min(10, self.maxnumsr + 1)
        
        while channels_found < limit:
            stv = -1.0
            stl = -1
            for y in range(len(supres_list)):
                if supres_list[y][0] > stv and supres_list[y][0] >= (self.minstrength * 20):
                    stv = supres_list[y][0]
                    stl = y
            
            if stl >= 0:
                hh = supres_list[stl][1]
                ll = supres_list[stl][2]
                stren = supres_list[stl][0]
                suportresistance.append({'hi': hh, 'lo': ll, 'stren': stren})
                
                for y in range(len(supres_list)):
                    p_hi = supres_list[y][1]
                    p_lo = supres_list[y][2]
                    if (p_hi <= hh and p_hi >= ll) or (p_lo <= hh and p_lo >= ll):
                        supres_list[y][0] = -1
                channels_found += 1
            else:
                break
        
        suportresistance.sort(key=lambda x: x['stren'], reverse=True)
        
        final_channels = []
        current_close = close_vals[-1]
        
        for ch in suportresistance:
            upper = ch['hi']
            lower = ch['lo']
            if upper == 0 and lower == 0: continue
            
            midpoint = (upper + lower) / 2
            
            # Determine type relative to current price
            # Using a small buffer? No, simple comparison is safer for now.
            if current_close >= midpoint:
                channel_type = 'SUPPORT'
            else:
                channel_type = 'RESISTANCE'
            
            final_channels.append({
                'upper': round(upper, 4),
                'lower': round(lower, 4),
                'midpoint': round(midpoint, 4),
                'type': channel_type,
                'strength': int(ch['stren'])
            })
            
        return final_channels

def process_multi_symbol_data(input_file: str, output_file: str, **kwargs):
    print(f"📊 Reading data from {input_file}...")
    try:
        df = pd.read_csv(input_file)
        # Ensure column names are standardized just in case
        df.columns = [c.lower() for c in df.columns]
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return pd.DataFrame()
    
    # Updated required cols
    required_cols = ['symbol', 'date', 'close', 'low', 'high']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    symbols = df['symbol'].unique()
    print(f"📈 Found {len(symbols)} symbols")
    
    flat_results = []
    processed = 0
    skipped = 0
    
    start_time = time.time()
    
    for idx, symbol in enumerate(symbols, 1):
        if idx % 50 == 0:
            print(f"   Processing... [{idx}/{len(symbols)}]", end='\r')
            
        symbol_df = df[df['symbol'] == symbol].copy().sort_values('date')
        
        min_required = kwargs.get('loopback', 290) + 50
        if len(symbol_df) < min_required:
            skipped += 1
            continue
        
        try:
            calculator = SupportResistanceCalculator(**kwargs)
            channels = calculator.calculate_channels(symbol_df)
            
            current_close = symbol_df['close'].iloc[-1]
            
            # Filter and Sort Logic for "Closest 2"
            supports = [c for c in channels if c['type'] == 'SUPPORT']
            resistances = [c for c in channels if c['type'] == 'RESISTANCE']
            
            # Sort supports: Closest to price (Descending order of midpoint)
            supports.sort(key=lambda x: x['midpoint'], reverse=True)
            
            # Sort resistances: Closest to price (Ascending order of midpoint)
            resistances.sort(key=lambda x: x['midpoint'], reverse=False)
            
            # Take top 2
            closest_supports = supports[:2]
            closest_resistances = resistances[:2]
            
            row = {
                'symbol': symbol,
                'date': symbol_df['date'].iloc[-1],
                'close': current_close
            }
            
            # Flatten Supports
            for i, sup in enumerate(closest_supports, 1):
                row[f'support_{i}_lower'] = sup['lower']
                row[f'support_{i}_upper'] = sup['upper']
                row[f'support_{i}_mid'] = sup['midpoint']
                row[f'support_{i}_strength'] = sup['strength']
                
            # Flatten Resistances
            for i, res in enumerate(closest_resistances, 1):
                row[f'resistance_{i}_lower'] = res['lower']
                row[f'resistance_{i}_upper'] = res['upper']
                row[f'resistance_{i}_mid'] = res['midpoint']
                row[f'resistance_{i}_strength'] = res['strength']
            
            flat_results.append(row)
            processed += 1
                
        except Exception as e:
            print(f"  ❌ Error processing {symbol}: {str(e)}")
            skipped += 1
            continue
    
    print(f"\n⏱️  Processing took {time.time() - start_time:.2f} seconds")
    
    if not flat_results:
        print("\n⚠️  No results to save!")
        return pd.DataFrame()
    
    results_df = pd.DataFrame(flat_results)
    
    # Ensure all columns exist even if no stocks had resistances etc
    expected_cols = [
        'support_1_lower', 'support_1_upper', 'support_1_mid', 'support_1_strength',
        'support_2_lower', 'support_2_upper', 'support_2_mid', 'support_2_strength',
        'resistance_1_lower', 'resistance_1_upper', 'resistance_1_mid', 'resistance_1_strength',
        'resistance_2_lower', 'resistance_2_upper', 'resistance_2_mid', 'resistance_2_strength'
    ]
    for col in expected_cols:
        if col not in results_df.columns:
            results_df[col] = np.nan
            
    print(f"\n💾 Saving flattened results to {output_file}...")
    results_df.to_csv(output_file, index=False)
    print(f"✅ COMPLETED! Results saved.")
    
    print(f"📊 Total symbols with results: {len(results_df)}")
    print(f"📈 Symbols processed: {processed}")
    print(f"⚠️  Symbols skipped: {skipped}")
    
    return results_df

if __name__ == "__main__":
    print("="*70)
    print("🎯 SUPPORT/RESISTANCE CALCULATOR (CSV OPTIMIZED)")
    print("="*70)
    
    params = {
        'prd': 10,
        'ppsrc': 'High/Low',
        'channel_w': 8,
        'minstrength': 1,
        'maxnumsr': 10,
        'loopback': 290
    }
    
    # Process 4S Data ONLY and Output CSV
    print("\n" + "="*30 + " PROCESSING 4S DATA " + "="*30)
    process_multi_symbol_data(
        input_file='4s_data.csv',
        output_file='SR_4S.csv', # Changed to CSV
        **params
    )

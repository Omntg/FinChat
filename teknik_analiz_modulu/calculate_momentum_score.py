import pandas as pd
import numpy as np
import traceback

# --- BEGIN: market-ready momentum v2 ---
def winsorize_arr(a, low_p=1, high_p=99):
    a = np.array(a, dtype=float)
    mask = np.isfinite(a)
    if mask.sum() == 0:
        return a
    low = np.nanpercentile(a[mask], low_p)
    high = np.nanpercentile(a[mask], high_p)
    a_clipped = np.copy(a)
    a_clipped[a_clipped < low] = low
    a_clipped[a_clipped > high] = high
    return a_clipped

def collect_universe_stats_v2(df_all,
                              horizons=(1,5,20,60,120),
                              weights_long=(0.30,0.25,0.20,0.15,0.10),
                              weights_short=(0.5,0.3,0.2,0,0),
                              vol_window=60,
                              min_bars=60):
    """
    Collect arrays: mhwr_short_pos_all, vam_pos_all, accel_pos_all for universe-level caps.
    accel_pos_all uses accel_z computed per-symbol (sm_short derivative / std(sm_short)).
    """
    mhwr_short_list = []
    vam_list = []
    accel_list = []
    
    print("Collecting universe statistics (v2)...")
    for symbol, g in df_all.groupby('symbol'):
        g = g.sort_values('date').reset_index(drop=True)
        if len(g) < min_bars: 
            continue
        close = g['close'].astype(float).values
        n = len(close)
        # horizon returns
        horizon_returns = {}
        for h in horizons:
            r = np.full(n, np.nan)
            if n > h:
                r[h:] = close[h:] / close[:-h] - 1.0
            horizon_returns[h] = r
        # MHWR short & long
        ws = np.array(weights_short); ws = ws / ws.sum()
        wl = np.array(weights_long); wl = wl / wl.sum()
        mhwr_short = np.zeros(n)
        mhwr_long = np.zeros(n)
        for idx, h in enumerate(horizons):
            r = np.nan_to_num(horizon_returns[h], nan=0.0)
            mhwr_long += wl[idx] * r
            mhwr_short += ws[idx] * r
        # vol & vam using long for quality
        daily_ret = np.concatenate(([np.nan], close[1:] / close[:-1] - 1.0))
        vol = pd.Series(daily_ret).rolling(window=vol_window, min_periods=5).std(ddof=0).values
        with np.errstate(divide='ignore', invalid='ignore'):
            vam = mhwr_long / np.maximum(vol, 1e-9)
        # accel: sm_short derivative
        short_mom = np.nan_to_num(horizon_returns[5], nan=0.0) if 5 in horizons else np.nan_to_num(horizon_returns[horizons[1]], nan=0.0)
        sm_short = pd.Series(short_mom).rolling(window=3, min_periods=1).mean().values
        sm_short_prev = np.concatenate(([np.nan], sm_short[:-1]))
        accel = np.nan_to_num(sm_short - sm_short_prev, nan=0.0)
        accel_std = np.nanstd(sm_short) if np.isfinite(np.nanstd(sm_short)) and np.nanstd(sm_short)>0 else 1e-6
        accel_z = accel / accel_std
        # collect positives
        pos_mhwr_short = mhwr_short[np.isfinite(mhwr_short) & (mhwr_short>0)]
        pos_vam = vam[np.isfinite(vam) & (vam>0)]
        pos_accel = accel_z[np.isfinite(accel_z) & (accel_z>0)]
        if len(pos_mhwr_short) > 0:
            mhwr_short_list.append(pos_mhwr_short)
        if len(pos_vam) > 0:
            vam_list.append(pos_vam)
        if len(pos_accel) > 0:
            accel_list.append(pos_accel)
            
    if len(mhwr_short_list)==0:
        return None
        
    flat_mhwr_short = np.concatenate(mhwr_short_list)
    flat_vam = np.concatenate(vam_list) if len(vam_list)>0 else np.array([])
    flat_accel = np.concatenate(accel_list) if len(accel_list)>0 else np.array([])
    
    stats = {
        'mhwr_short_pos_all': winsorize_arr(flat_mhwr_short,1,99),
        'vam_pos_all': winsorize_arr(flat_vam,1,99) if flat_vam.size>0 else np.array([]),
        'accel_pos_all': winsorize_arr(flat_accel,1,99) if flat_accel.size>0 else np.array([])
    }
    return stats

def compute_momentum_score_final_v2(df,
                                    horizons=(1,5,20,60,120),
                                    weights_long=(0.30,0.25,0.20,0.15,0.10),
                                    weights_short=(0.5,0.3,0.2,0,0),
                                    vol_window=60,
                                    mhwr_cap_pctile=90,
                                    vam_cap_pctile=90,
                                    accel_cap_pctile=90,
                                    cap_scope='universe',
                                    universe_stats=None,
                                    cons_window=20,
                                    accel_window=3,
                                    accel_cap_abs=0.10,
                                    surge_cap=2.0,
                                    exhaustion_penalty_max=0.4,
                                    double_count_penalty_max=0.5,
                                    eps=1e-9):
    """
    v2: acceleration-priority, MHWR_short for A, adaptive accel cap.
    returns df with component columns and momentum_score
    """
    df = df.copy().reset_index(drop=True)
    n = len(df)
    if n==0:
        return df
    close = df['close'].astype(float).values
    daily_ret = np.concatenate(([np.nan], close[1:] / close[:-1] - 1.0))
    # horizon returns
    horizon_returns = {}
    for h in horizons:
        r = np.full(n, np.nan)
        if n > h:
            r[h:] = close[h:] / close[:-h] - 1.0
        horizon_returns[h] = r
    # mhwr_short and mhwr_long
    ws = np.array(weights_short); ws = ws / ws.sum()
    wl = np.array(weights_long); wl = wl / wl.sum()
    mhwr_short = np.zeros(n); mhwr_long = np.zeros(n)
    for idx,h in enumerate(horizons):
        r = np.nan_to_num(horizon_returns[h], nan=0.0)
        mhwr_short += ws[idx] * r
        mhwr_long  += wl[idx] * r
    # vol & vam (long)
    vol = pd.Series(daily_ret).rolling(window=vol_window, min_periods=5).std(ddof=0).values
    with np.errstate(divide='ignore', invalid='ignore'):
        vam_raw = mhwr_long / np.maximum(vol, eps)
    vam_raw = np.nan_to_num(vam_raw, nan=0.0, posinf=0.0, neginf=0.0)
    # accel computation (smoothed derivative of short_mom)
    short_h = 5 if 5 in horizons else horizons[1]
    short_mom = np.nan_to_num(horizon_returns.get(short_h, np.zeros(n)), nan=0.0)
    sm_short = pd.Series(short_mom).rolling(window=accel_window, min_periods=1).mean().values
    sm_short_prev = np.concatenate(([np.nan], sm_short[:-1]))
    accel = np.nan_to_num(sm_short - sm_short_prev, nan=0.0)  # derivative
    accel_std = np.nanstd(sm_short) if (np.isfinite(np.nanstd(sm_short)) and np.nanstd(sm_short)>0) else 1e-6
    accel_z = accel / accel_std
    # winsorize arrays
    mhwr_short_w = winsorize_arr(mhwr_short,1,99)
    vam_w = winsorize_arr(vam_raw,1,99)
    accel_w = winsorize_arr(accel_z,1,99)
    # caps (universe or local)
    if cap_scope=='universe' and universe_stats is not None:
        mhwr_cap_val = float(np.percentile(universe_stats['mhwr_short_pos_all'], mhwr_cap_pctile)) if universe_stats.get('mhwr_short_pos_all') is not None else 0.25
        vam_cap_val = float(np.percentile(universe_stats['vam_pos_all'], vam_cap_pctile)) if universe_stats.get('vam_pos_all') is not None and len(universe_stats['vam_pos_all'])>0 else 0.6
        accel_cap_val = float(np.percentile(universe_stats['accel_pos_all'], accel_cap_pctile)) if universe_stats.get('accel_pos_all') is not None and len(universe_stats['accel_pos_all'])>0 else accel_cap_abs
    else:
        pos_mhwr_local = mhwr_short_w[mhwr_short_w>0]
        pos_vam_local = vam_w[vam_w>0]
        pos_accel_local = accel_w[accel_w>0]
        mhwr_cap_val = float(np.percentile(pos_mhwr_local, mhwr_cap_pctile)) if len(pos_mhwr_local)>=10 else 0.25
        vam_cap_val  = float(np.percentile(pos_vam_local, vam_cap_pctile)) if len(pos_vam_local)>=10 else 0.6
        accel_cap_val = float(np.percentile(pos_accel_local, accel_cap_pctile)) if len(pos_accel_local)>=10 else accel_cap_abs
    mhwr_cap_val = max(mhwr_cap_val, 1e-6)
    vam_cap_val = max(vam_cap_val, 1e-6)
    accel_cap_val = max(accel_cap_val, 1e-6)
    # weights (accel priority)
    WD = 35.0; WB=25.0; WC=15.0; WA=15.0; WE=10.0
    # A_score (short MHWR) with milder exhaustion
    rawA = np.nan_to_num(mhwr_short_w, nan=0.0) / mhwr_cap_val
    rawA = np.clip(rawA, 0.0, 3.0)
    # exhaustion & dist20 milder: only penalize run_pct>0.95 or dist20>0.25
    win_ext=120
    s_close = pd.Series(close)
    rmin = s_close.rolling(window=win_ext, min_periods=1).min().values
    rmax = s_close.rolling(window=win_ext, min_periods=1).max().values
    range120 = np.maximum(rmax - rmin, 1e-9)
    run_pct = np.clip((close - rmin) / range120, 0.0, 1.0)
    exhaustion = np.clip((run_pct - 0.95)/0.05, 0.0, 1.0)  # penalty when in top 5% of range
    sma20 = s_close.rolling(window=20, min_periods=1).mean().values
    dist20 = (close - sma20) / np.maximum(sma20,1e-9)
    dist_pen = np.clip((dist20 - 0.25)/0.25, 0.0, 1.0)
    exh_factor = np.maximum(exhaustion, dist_pen)
    A_score = WA * rawA * (1.0 - exhaustion_penalty_max * exh_factor)
    A_score = np.clip(A_score, 0.0, WA)
    # B_score (VAM smooth) with A-penalty soft
    B_raw_smooth = np.tanh((vam_w / vam_cap_val) * 0.9)
    scaleB = WB / np.tanh(0.9)
    B_score_raw = np.clip(B_raw_smooth * scaleB, 0.0, WB)
    A_frac = np.clip(A_score / WA, 0.0, 1.0)
    B_score = B_score_raw * (1.0 - double_count_penalty_max * A_frac)
    B_score = np.clip(B_score, 0.0, WB)
    # C_score magnitude-aware
    dr = daily_ret.copy()
    pos_sum = pd.Series(np.where(dr>0, dr, 0.0)).rolling(window=cons_window, min_periods=1).sum().values
    abs_sum = pd.Series(np.abs(dr)).rolling(window=cons_window, min_periods=1).sum().values
    with np.errstate(divide='ignore', invalid='ignore'):
        cons_ratio = np.where(abs_sum>0, pos_sum / abs_sum, 0.0)
    C_score = np.clip(cons_ratio * WC, 0.0, WC)
    # D_score acceleration — use accel_w positive part, smooth tanh scaling
    accel_pos = np.maximum(accel_w, 0.0)
    # scale as tanh(accel_pos / accel_cap_val * k) to WD
    D_raw = np.tanh((accel_pos / accel_cap_val) * 1.0)  # k=1.0
    D_score = np.clip(D_raw * WD / np.tanh(1.0), 0.0, WD)
    # E_score
    recent_std = pd.Series(daily_ret).rolling(window=cons_window, min_periods=5).std(ddof=0).values
    with np.errstate(divide='ignore', invalid='ignore'):
        surge_z = np.nan_to_num(daily_ret, nan=0.0) / np.maximum(recent_std, eps)
    if np.isfinite(surge_z).any():
        low_v = np.nanpercentile(surge_z[np.isfinite(surge_z)], 1)
        high_v = np.nanpercentile(surge_z[np.isfinite(surge_z)], 99)
        surge_z_w = np.clip(surge_z, low_v, high_v)
    else:
        surge_z_w = surge_z
    E_score = np.clip(surge_z_w / max(surge_cap, eps) * WE, 0.0, WE)
    total = A_score + B_score + C_score + D_score + E_score
    total = np.clip(total, 0.0, 100.0)
    # attach
    df['mhwr_short'] = mhwr_short
    df['mhwr_short_w'] = mhwr_short_w
    df['vam_w'] = vam_w
    df['accel_z'] = accel_z
    df['A_score'] = A_score
    df['B_score'] = B_score
    df['C_score'] = C_score
    df['D_score'] = D_score
    df['E_score'] = E_score
    df['momentum_score'] = total
    # Delta Calculation
    df['momentum_score_delta'] = df['momentum_score'].diff(periods=5).fillna(0)
    
    df['used_mhwr_short_cap'] = mhwr_cap_val
    df['used_vam_cap'] = vam_cap_val
    df['used_accel_cap'] = accel_cap_val
    df['run_pct_120'] = run_pct
    df['dist20'] = dist20

    # Labels
    df['momentum_label'] = 'Trend Yok/Ters'
    df.loc[df['momentum_score'] >= 80, 'momentum_label'] = 'Güçlü Momentum'
    df.loc[(df['momentum_score'] >= 60) & (df['momentum_score'] < 80), 'momentum_label'] = 'Orta Momentum'
    df.loc[(df['momentum_score'] >= 40) & (df['momentum_score'] < 60), 'momentum_label'] = 'Zayıf/Kararsız'

    return df
# --- END: market-ready momentum v2 ---

if __name__ == "__main__":
    infile = '1D_data.csv'
    output_file = 'momentum_score_results.csv'
    
    print(f"Loading market data from {infile}...")
    try:
        df_all = pd.read_csv(infile)
        
        # Standardize
        df_all.columns = [c.strip().lower() for c in df_all.columns]
        if 'symbol' in df_all.columns:
            df_all['symbol'] = df_all['symbol'].astype(str).str.strip().str.upper()
        
        if 'date' in df_all.columns:
            df_all['date'] = pd.to_datetime(df_all['date'])
            df_all.sort_values(by=['symbol', 'date'], inplace=True)
            
        # 1. Collect Universe Stats
        uni_stats = collect_universe_stats_v2(df_all)
        
        if uni_stats is None:
            print("Not enough data to calculate universe stats.")
            exit()
            
        final_df = pd.DataFrame()
        used_pct = 90
        
        # Adaptive Percentile Loop
        # We try strict (90) first. If few strong stocks (score>=80) are found, we relax to 85, then 80.
        for pct in [90, 85, 80]:
            print(f"\n--- Testing Universe Percentile: {pct} ---")
            
            # Print Caps for info
            mhwr_c = np.percentile(uni_stats['mhwr_short_pos_all'], pct)
            vam_c = np.percentile(uni_stats['vam_pos_all'], pct)
            accel_c = np.percentile(uni_stats['accel_pos_all'], pct) if len(uni_stats['accel_pos_all']) > 0 else 0.1
            print(f"Caps: MHWR_Short={mhwr_c:.4f}, VAM={vam_c:.4f}, Accel_Z={accel_c:.4f}")
            
            temp_results = []
            for symbol, group in df_all.groupby('symbol'):
                if len(group) < 30:
                    continue
                
                scored_group = compute_momentum_score_final_v2(
                    group, 
                    cap_scope='universe', 
                    universe_stats=uni_stats,
                    mhwr_cap_pctile=pct,
                    vam_cap_pctile=pct,
                    accel_cap_pctile=pct
                )
                temp_results.append(scored_group.iloc[-1])
            
            if not temp_results:
                continue
                
            df_res = pd.DataFrame(temp_results)
            count_80 = len(df_res[df_res['momentum_score'] >= 80])
            print(f"Symbols with Score >= 80: {count_80}")
            
            final_df = df_res
            used_pct = pct
            
            if count_80 >= 5:
                print(f"Sufficient signal found ({count_80} stocks). Finalizing with P={pct}.")
                break
            else:
                if pct > 80:
                    print("Signal too weak. Relaxing constraints...")
        
        if final_df.empty:
            print("No results generated.")
        else:
            final_df.sort_values(by='momentum_score', ascending=False, inplace=True)
            
            display_cols = ['symbol', 'date', 'close', 'momentum_score', 'momentum_score_delta', 'momentum_label', 
                            'A_score', 'B_score', 'C_score', 'D_score', 'E_score', 
                            'used_accel_cap']
            
            print(f"\n--- Top 20 Strongest Momentum (v4 - P{used_pct}) ---")
            print(final_df[display_cols].head(20).to_string(index=False))
            
            print("\n--- Bottom 10 Weakest ---")
            print(final_df[display_cols].tail(10).to_string(index=False))
            
            final_df.to_csv(output_file, index=False)
            print(f"\nSaved v4 results to: {output_file}")
            
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
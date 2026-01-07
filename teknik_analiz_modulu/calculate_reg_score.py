# reg_score_selection_directional_v2.py
# Python 3.8+
import numpy as np
import pandas as pd

# -------------------------
# Utility: Pearson (X vs Y)
# -------------------------
def pearson_r_for_series(Y):
    """
    Pearson correlation between X = [0..len(Y)-1] and Y.
    Returns r (can be negative). If degenerate (zero variance), returns np.nan.
    """
    Y = np.asarray(Y, dtype=float)
    n = Y.size
    if n < 2:
        return np.nan
    X = np.arange(n, dtype=float)
    Xm, Ym = X.mean(), Y.mean()
    Xd, Yd = X - Xm, Y - Ym
    num = np.sum(Xd * Yd)
    den = np.sqrt(np.sum(Xd ** 2) * np.sum(Yd ** 2))
    if den == 0:
        return np.nan
    return num / den

# -------------------------
# Core: compute_reg_score (updated tightness + direction-agnostic)
# -------------------------
def compute_reg_score(df,
                      window=60,
                      slope_cap_pct=0.5,
                      slope_min_pct=None,
                      spread_cap_pct=2.0,
                      tightness_scale=1.5,
                      R2_thr=0.6,
                      bars_cap_stability=20,
                      half_width_multiplier=2.0):
    """
    Regression channel scoring (direction-agnostic magnitudes).
    Key updates:
     - slope_score uses absolute slope -> both up/dn strong trends get points
     - tightness uses a relaxed linear scale with 'tightness_scale' factor
       (so spread_pct up to spread_cap_pct * tightness_scale will gradually reduce score to zero)
     - stability uses abs(slope_pct) & R2 condition (direction-agnostic)
     - pos is direction-aware (aligned with direction gives positive pos_score)
    Inputs:
      - slope_cap_pct, spread_cap_pct are percentages (e.g. 0.20 means 0.20%)
      - tightness_scale: multiplier to soften threshold (default 1.5)
    Returns df with added diagnostic columns (including spread_pct).
    """
    df = df.copy().reset_index(drop=True)
    n = len(df)
    if n == 0:
        return df

    # Initialize arrays
    slope_raw_arr = np.full(n, np.nan)
    slope_pct_arr = np.full(n, np.nan)
    R2_arr = np.full(n, np.nan)
    resid_std_arr = np.full(n, np.nan)
    center_arr = np.full(n, np.nan)
    pos_arr = np.full(n, np.nan)
    spread_pct_arr = np.full(n, np.nan)

    # Precompute X constants
    if window < 2:
        raise ValueError("window must be >= 2")
    X = np.arange(window, dtype=float)
    X_mean = (window - 1) / 2.0
    X_dev = X - X_mean
    Sxx = np.sum(X_dev ** 2)
    closes = df['close'].values.astype(float)

    for i in range(window - 1, n):
        Y = closes[i - window + 1 : i + 1]
        if not np.isfinite(Y).all():
            continue
        Y_mean = Y.mean()
        Y_dev = Y - Y_mean
        Sxy = np.sum(X_dev * Y_dev)
        slope_raw = Sxy / Sxx
        intercept = Y_mean - slope_raw * X_mean

        SS_tot = np.sum(Y_dev ** 2)
        if SS_tot > 0:
            preds = slope_raw * X + intercept
            residuals = Y - preds
            SS_res = np.sum(residuals ** 2)
            R2 = 1.0 - (SS_res / SS_tot)
            resid_std = np.sqrt(SS_res / window)  # population std
        else:
            R2 = 0.0
            resid_std = 0.0

        slope_pct = (slope_raw / Y_mean) * 100.0 if Y_mean != 0 else 0.0
        center_last = slope_raw * (window - 1) + intercept
        half_width = max(1e-9, half_width_multiplier * resid_std)
        price_t = Y[-1]
        pos = (price_t - center_last) / half_width

        slope_raw_arr[i] = slope_raw
        slope_pct_arr[i] = slope_pct
        R2_arr[i] = R2
        resid_std_arr[i] = resid_std
        center_arr[i] = center_last
        pos_arr[i] = pos
        # store spread pct (sigma / mean * 100) for diagnostics & scoring
        spread_pct_arr[i] = (resid_std / Y_mean) * 100.0 if Y_mean != 0 else np.nan

    # slope_min_pct default (used for stability condition)
    if slope_min_pct is None:
        slope_min_pct = max(0.001, 0.10 * slope_cap_pct)

    # ----- SUB-SCORES -----
    # 1) Slope score (absolute magnitude) -> direction-agnostic
    slope_score = np.clip(np.nan_to_num(np.abs(slope_pct_arr), nan=0.0) / slope_cap_pct * 35.0, 0.0, 35.0)

    # 2) Fit score (R^2) -> direction-agnostic by nature
    fit_score = np.clip(np.nan_to_num(R2_arr, nan=0.0) * 25.0, 0.0, 25.0)

    # 3) Tightness: relaxed linear mapping using tightness_scale
    #    score = 15 * max(0, 1 - spread_pct / (spread_cap_pct * tightness_scale))
    #    This makes the cap softer; e.g. spread up to 1.5x cap still gives gradual scores.
    with np.errstate(divide='ignore', invalid='ignore'):
        sp = np.nan_to_num(spread_pct_arr, nan=1e9)
    tightness_score = (1.0 - np.clip(sp / (spread_cap_pct * tightness_scale), 0.0, 1.0)) * 15.0
    tightness_score = np.clip(tightness_score, 0.0, 15.0)

    # 4) Direction (sign) and pos (direction-aware)
    direction_raw = np.sign(slope_raw_arr)  # +1, -1, 0
    direction = np.nan_to_num(direction_raw, nan=0.0)

    # pos_for_dir: multiply pos by direction so that alignment yields positive values both up/down
    pos_for_dir = np.where(direction == 0, pos_arr, pos_arr * direction)
    pos_clip = np.clip(pos_for_dir, -1.0, 2.0)
    pos_score = ((pos_clip + 1.0) / 3.0) * 10.0
    pos_score = np.clip(np.nan_to_num(pos_score, nan=5.0), 0.0, 10.0)

    # 5) Stability: consecutive bars where abs(slope_pct) >= slope_min_pct & R2 >= R2_thr (direction-agnostic)
    cond = (np.abs(slope_pct_arr) >= slope_min_pct) & (R2_arr >= R2_thr)
    cond_series = pd.Series(cond, index=df.index)
    stability_count = cond_series.groupby((~cond_series).cumsum()).cumsum()
    stability_count = stability_count.where(cond_series, 0)
    stability_score = (stability_count / bars_cap_stability) * 15.0
    stability_score = np.clip(stability_score.fillna(0).values, 0.0, 15.0)

    # Total score
    reg_score = slope_score + fit_score + tightness_score + pos_score + stability_score
    reg_score = np.clip(reg_score, 0.0, 100.0)

    # Attach diagnostics to df
    df['reg_slope_raw'] = slope_raw_arr
    df['reg_slope_pct'] = slope_pct_arr
    df['reg_direction'] = direction.astype(int)  # -1,0,1
    df['reg_R2'] = R2_arr
    df['reg_resid_std'] = resid_std_arr
    df['reg_center'] = center_arr
    df['reg_pos'] = pos_arr
    df['reg_spread_pct'] = spread_pct_arr
    df['reg_score'] = reg_score

    df['score_slope'] = slope_score
    df['score_fit'] = fit_score
    df['score_tight'] = tightness_score
    df['score_pos'] = pos_score
    df['score_stable'] = stability_score

    # Labels (strength + direction text)
    labels = np.full(n, 'NaN', dtype=object)
    for i in range(n):
        s = reg_score[i]
        d = direction[i]
        if np.isnan(s):
            labels[i] = 'NaN'
            continue
        if s >= 80:
            lbl_strength = 'Güçlü'
        elif s >= 60:
            lbl_strength = 'Orta güç'
        elif s >= 40:
            lbl_strength = 'Zayıf/kararsız'
        else:
            lbl_strength = 'Trend yok/ters'
        if lbl_strength == 'Trend yok/ters':
            labels[i] = lbl_strength
        else:
            if d > 0:
                labels[i] = f"{lbl_strength} yükselen"
            elif d < 0:
                labels[i] = f"{lbl_strength} düşen"
            else:
                labels[i] = f"{lbl_strength}"
    df['reg_label'] = labels

    return df

# -------------------------
# Selection + Multi-run (pearson-based window pick)
# -------------------------
def pick_best_window_by_pearson(df_sym, candidate_windows):
    """
    Evaluate Pearson r for each candidate window using the LAST window of that length.
    Return the window with highest |r| and the Pearson r (signed).
    """
    best_w = None
    best_r = np.nan
    n = len(df_sym)
    for w in candidate_windows:
        if n < w:
            continue
        Y = df_sym['close'].values[-w:]
        r = pearson_r_for_series(Y)
        if np.isnan(r):
            continue
        if best_w is None or abs(r) > abs(best_r):
            best_w = w
            best_r = r
    return best_w, best_r

def multi_select_and_score(df_all,
                           short_range=(55, 89),
                           mid_range=(89, 144),
                           long_range=(144, 233),
                           fixed_params=None,
                           R2_thr=0.6,
                           half_width_multiplier=2.0,
                           tightness_scale=1.5,
                           out_csv='reg_score_results.csv'):
    """
    For each symbol:
      - pick best short/mid/long window by max |pearson|
      - compute regression scores for chosen windows using fixed_params (deterministic)
    fixed_params: dict with keys 'short','mid','long' containing thresholds
    """
    print("Starting window selection + scoring (v2)...")

    # Default deterministic thresholds (percent units)
    if fixed_params is None:
        fixed_params = {
            'short': {'slope_cap_pct':0.20, 'slope_min_pct':0.08, 'spread_cap_pct':6.0, 'bars_cap_stability':10},
            'mid':   {'slope_cap_pct':0.12, 'slope_min_pct':0.05, 'spread_cap_pct':5.0, 'bars_cap_stability':15},
            'long':  {'slope_cap_pct':0.06, 'slope_min_pct':0.02, 'spread_cap_pct':4.0, 'bars_cap_stability':20},
        }

    symbols = np.unique(df_all['symbol'])
    results = []

    for sym in symbols:
        g = df_all[df_all['symbol'] == sym].sort_values('date').reset_index(drop=True)
        n = len(g)
        if n < 2:
            continue

        short_candidates = list(range(short_range[0], min(short_range[1], n) + 1))
        mid_candidates = list(range(mid_range[0], min(mid_range[1], n) + 1))
        long_candidates = list(range(long_range[0], min(long_range[1], n) + 1))

        short_w, short_r = pick_best_window_by_pearson(g, short_candidates)
        mid_w, mid_r = pick_best_window_by_pearson(g, mid_candidates)
        long_w, long_r = pick_best_window_by_pearson(g, long_candidates)

        row = {'symbol': sym}

        def compute_and_attach(w_selected, group_name, pearson_r):
            if w_selected is None:
                keys = ['chosen_w','pearson_r','date','close',
                        'reg_score','reg_score_delta','reg_label','reg_direction',
                        'reg_slope_pct','reg_R2','reg_resid_std','reg_spread_pct','reg_pos',
                        'score_slope','score_fit','score_tight','score_pos','score_stable']
                return {f"{k}_{group_name}": np.nan for k in keys}
            params = fixed_params[group_name]
            res = compute_reg_score(g,
                                    window=w_selected,
                                    slope_cap_pct=params['slope_cap_pct'],
                                    slope_min_pct=params['slope_min_pct'],
                                    spread_cap_pct=params['spread_cap_pct'],
                                    tightness_scale=tightness_scale,
                                    R2_thr=R2_thr,
                                    bars_cap_stability=params['bars_cap_stability'],
                                    half_width_multiplier=half_width_multiplier)
            valid_idx = np.where(~np.isnan(res['reg_score'].values))[0]
            if len(valid_idx) == 0:
                return {f"{k}_{group_name}": np.nan for k in ['chosen_w','pearson_r','date','close',
                                                              'reg_score','reg_score_delta','reg_label','reg_direction',
                                                              'reg_slope_pct','reg_R2','reg_resid_std','reg_spread_pct','reg_pos',
                                                              'score_slope','score_fit','score_tight','score_pos','score_stable']}
            last_i = valid_idx[-1]
            
            # Calculate Delta (Current - 5 bars ago)
            # Use the SAME window length logic which compute_reg_score applied to the whole series
            prev_i = last_i - 5
            reg_score_delta = np.nan
            if prev_i >= 0:
                 # Check if prev_i has a valid score (it might be NaN if it was early in the series)
                 s_curr = res.at[last_i, 'reg_score']
                 s_prev = res.at[prev_i, 'reg_score']
                 if not np.isnan(s_prev):
                     reg_score_delta = s_curr - s_prev

            out = {
                f"chosen_w_{group_name}": w_selected,
                f"pearson_r_{group_name}": float(pearson_r) if not np.isnan(pearson_r) else np.nan,
                f"date_{group_name}": res.at[last_i,'date'],
                f"close_{group_name}": float(res.at[last_i,'close']) if 'close' in res.columns else np.nan,
                f"reg_score_{group_name}": float(res.at[last_i,'reg_score']),
                f"reg_score_delta_{group_name}": float(reg_score_delta),
                f"reg_label_{group_name}": res.at[last_i,'reg_label'],
                f"reg_direction_{group_name}": int(res.at[last_i,'reg_direction']),
                f"reg_slope_pct_{group_name}": float(res.at[last_i,'reg_slope_pct']),
                f"reg_R2_{group_name}": float(res.at[last_i,'reg_R2']),
                f"reg_resid_std_{group_name}": float(res.at[last_i,'reg_resid_std']),
                f"reg_spread_pct_{group_name}": float(res.at[last_i,'reg_spread_pct']),
                f"reg_pos_{group_name}": float(res.at[last_i,'reg_pos']),
                f"score_slope_{group_name}": float(res.at[last_i,'score_slope']),
                f"score_fit_{group_name}": float(res.at[last_i,'score_fit']),
                f"score_tight_{group_name}": float(res.at[last_i,'score_tight']),
                f"score_pos_{group_name}": float(res.at[last_i,'score_pos']),
                f"score_stable_{group_name}": float(res.at[last_i,'score_stable']),
            }
            return out

        row.update(compute_and_attach(short_w, 'short', short_r))
        row.update(compute_and_attach(mid_w, 'mid', mid_r))
        row.update(compute_and_attach(long_w, 'long', long_r))

        results.append(row)

    final_df = pd.DataFrame(results)

    # Save used fixed params for trace
    for grp, key in [('short','short'), ('mid','mid'), ('long','long')]:
        final_df[f'fixed_slope_cap_{grp}'] = fixed_params[key]['slope_cap_pct']
        final_df[f'fixed_slope_min_{grp}'] = fixed_params[key]['slope_min_pct']
        final_df[f'fixed_spread_cap_{grp}'] = fixed_params[key]['spread_cap_pct']
        final_df[f'fixed_stability_bars_{grp}'] = fixed_params[key]['bars_cap_stability']

    final_df.to_csv(out_csv, index=False)
    print(f"Saved results to: {out_csv}")

    # Quick diagnostics
    for grp in ['short','mid','long']:
        col = f"reg_score_{grp}"
        if col in final_df.columns:
            s = final_df[col].dropna()
            print(f"Group {grp}: count={len(s)}, mean={s.mean():.2f}, median={s.median():.2f}, max={s.max():.2f}, >80={(s>=80).sum()}")

    return final_df

# -------------------------
# CLI runner
# -------------------------
if __name__ == "__main__":
    infile = '1D_data.csv'    # expected columns: symbol,date,close
    out = 'reg_score_results.csv'
    try:
        df_all = pd.read_csv(infile)
        if not {'symbol','date','close'}.issubset(df_all.columns):
            raise SystemExit("Input CSV must contain 'symbol','date','close' columns.")
        df_all.sort_values(['symbol','date'], inplace=True)
        final = multi_select_and_score(df_all,
                                       short_range=(55,89),
                                       mid_range=(89,144),
                                       long_range=(144,233),
                                       fixed_params=None,
                                       R2_thr=0.6,
                                       half_width_multiplier=2.0,
                                       tightness_scale=1.5,
                                       out_csv=out)
    except Exception as e:
        print("Error:", e)

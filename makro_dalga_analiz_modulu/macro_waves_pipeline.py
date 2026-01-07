import pandas as pd
import numpy as np
import json
import os
import re
import logging
from datetime import date, datetime, timedelta
from evds import evdsAPI

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# API Key - Strict with File Fallback
API_KEY = os.getenv("EVDS_API_KEY")

if not API_KEY:
    # Fallback: Try reading from file
    key_path = os.path.join("APIKEY_FOLDER", "api_key.txt")
    if os.path.exists(key_path):
        try:
            with open(key_path, "r", encoding="utf-8") as f:
                API_KEY = f.read().strip()
            logger.info("Loaded API Key from file.")
        except Exception as e:
            logger.warning(f"Could not read API Key file: {e}")

if not API_KEY:
    logger.error("EVDS_API_KEY not set in env or file. Exiting.")
    raise RuntimeError("EVDS_API_KEY environment variable not set and key file not found.")

def load_config(path="config.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_external_data(path="external_data.json"):
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_cds_history(path="cds_history.csv"):
    if not os.path.exists(path):
        return None
    try:
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        # Ensure index is datetime
        df.index = pd.to_datetime(df.index)
        return df['value']
    except Exception as e:
        logger.error(f"Error loading CDS history: {e}")
        return None

# ISO Date & Fetch
DEFAULT_START = "01-01-2010"

def fetch_data(evds, series_list, start_date=None):
    if start_date is None:
        start_date = f"01-01-{date.today().year - 5}"
        
    end_date = date.today().strftime("%d-%m-%Y")
    
    evds_series = [s for s in series_list if s and not s.startswith("EXT_")]
    flat_series = []
    for item in evds_series:
        if isinstance(item, list):
            flat_series.extend(item)
        elif item:
            flat_series.append(item)
            
    valid_series = list(set([s for s in flat_series if s]))
    
    if not valid_series:
        return pd.DataFrame()
        
    logger.info(f"Fetching series: {valid_series} (Start: {start_date}, End: {end_date})")
    try:
        df = evds.get_data(valid_series, startdate=start_date, enddate=end_date)
        if df is not None and not df.empty:
            return df
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"Error fetching data: {e}")
        return pd.DataFrame()

def clean_evds_df(df):
    """Standardizes EVDS DataFrame: sets index to Date, drops Tarih."""
    if df.empty: return df
    if 'Tarih' in df.columns:
        df['Date'] = pd.to_datetime(df['Tarih'], dayfirst=True, errors='coerce')
        df.dropna(subset=['Date'], inplace=True)
        df.set_index('Date', inplace=True)
        df.drop(columns=['Tarih'], inplace=True, errors='ignore')
    elif 'Date' in df.columns:
         df['Date'] = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce')
         df.set_index('Date', inplace=True)
    
    # Sort index to be safe
    df.sort_index(inplace=True)
    return df

def find_column_for_code(monthly_cols, series_code):
    if not series_code: return None
    if series_code in monthly_cols: return series_code
    
    clean = series_code.replace('.', '_')
    variants = [
        series_code, clean,
        series_code.upper(), clean.upper(),
        series_code.lower(), clean.lower()
    ]
    for v in variants:
        if v in monthly_cols: return v

    escaped = re.escape(series_code)
    pattern = escaped.replace(r'\.', r'[._]?')
    regex = re.compile(rf'(^|[^A-Z0-9]){pattern}($|[^A-Z0-9])', flags=re.I)
    
    candidates = [col for col in monthly_cols if regex.search(col)]
    candidates = list(dict.fromkeys(candidates))
    
    if len(candidates) == 1:
        return candidates[0]
    elif len(candidates) > 1:
        # Prefer exact match if possible
        if series_code in candidates: return series_code
        if clean in candidates: return clean
        logger.warning(f"Ambiguous columns for {series_code}: {candidates}. Skipping.")
        return None
    return None

def aggregate_series_to_monthly(series, freq, agg_method="last", daily_agg=None):
    if series.empty: return series
    
    # Ensure series is sorted
    series = series.sort_index()

    if freq == "monthly":
        return series.resample('M').last()
    
    elif freq == "weekly":
        if agg_method == "sum":
            return series.resample('M').sum()
        elif agg_method == "mean":
            return series.resample('M').mean()
        else:
            return series.resample('M').last()
            
    elif freq == "daily":
        daily_filled = series.asfreq('D').ffill()
        if daily_agg == "pct_30":
            # 30-day percentage change
            pct = daily_filled.pct_change(periods=30) * 100
            return pct.resample('M').last()
        elif daily_agg == "vol_30":
            # 30-day rolling volatility (annualized)
            vol = daily_filled.pct_change().rolling(window=30).std() * np.sqrt(252)
            return vol.resample('M').last()
        else:
            return series.resample('M').last()
            
    return series.resample('M').last()

def calculate_real_yoy(nominal_series, cpi_series):
    """
    Calculates Real YoY Growth: ((1 + Nom_YoY) / (1 + CPI_YoY)) - 1
    Input:
        nominal_series: Monthly Raw Level (e.g. Credit Stock)
        cpi_series: Monthly CPI Index (e.g. 100, 102, ...)
    """
    if nominal_series.empty or cpi_series.empty:
        return pd.Series(dtype=float)
        
    # Align indices
    common_idx = nominal_series.index.intersection(cpi_series.index)
    if common_idx.empty:
        return pd.Series(dtype=float)
        
    nom = nominal_series.loc[common_idx]
    cpi = cpi_series.loc[common_idx]
    
    # Calculate YoY for both
    nom_yoy = nom.pct_change(periods=12)
    cpi_yoy = cpi.pct_change(periods=12)
    
    # Real Calculation
    # real = (1 + nom) / (1 + infl) - 1
    real_growth = ((1 + nom_yoy) / (1 + cpi_yoy)) - 1
    
    return real_growth * 100  # Return as percentage

def winsorize_series(s, lower=0.01, upper=0.99):
    if s.empty: return s
    q_low = s.quantile(lower)
    q_high = s.quantile(upper)
    return s.clip(lower=q_low, upper=q_high)

def calculate_z_score(s, window=36, min_periods=12, eps=1e-8):
    roll_mean = s.rolling(window=window, min_periods=min_periods).mean()
    roll_std = s.rolling(window=window, min_periods=min_periods).std().fillna(0)
    roll_std = roll_std.clip(lower=eps)
    return (s - roll_mean) / roll_std

def normalize_min_max(s, window=120, min_periods=12):
    roll_min = s.rolling(window=window, min_periods=min_periods).min()
    roll_max = s.rolling(window=window, min_periods=min_periods).max()
    denom = (roll_max - roll_min).replace(0, np.nan)
    out = (s - roll_min) / denom
    return out.ffill().fillna(0.5)

def normalize_logistic(s, a=0.8, center_window=36):
    roll_mean = s.rolling(window=center_window, min_periods=12).mean()
    roll_std = s.rolling(window=center_window, min_periods=12).std().clip(lower=1e-8)
    s_std = (s - roll_mean) / roll_std
    s_std = s_std.fillna(0)
    s_clip = np.clip(s_std, -10, 10)
    return 1 / (1 + np.exp(-a * s_clip))

def get_state(val, thresholds):
    if pd.isna(val): return "Unknown"
    # Safely get thresholds or default
    t_falling = thresholds.get("falling", 0.4)
    t_neutral = thresholds.get("neutral", 0.6)
    t_rising = thresholds.get("rising", 0.8)
    
    if val < t_falling: return "Falling"
    if val < t_neutral: return "Neutral"
    if val < t_rising: return "Rising"
    return "High" # Or 'Overheated'

def apply_hysteresis(states_series, required_months=2):
    if states_series.empty: return states_series
    valid_states = [s for s in states_series if s not in ["Unknown", None, np.nan]]
    if not valid_states:
        return pd.Series(["Unknown"] * len(states_series), index=states_series.index)
    
    current_stable = valid_states[0]
    final_states = []
    candidate = None
    candidate_streak = 0
    
    for val in states_series:
        if val in ["Unknown", None, np.nan]:
            final_states.append(current_stable)
            continue
        
        if val == current_stable:
            candidate = None
            candidate_streak = 0
        else:
            if val == candidate:
                candidate_streak += 1
            else:
                candidate = val
                candidate_streak = 1
        
        if candidate_streak >= required_months:
            current_stable = candidate
            candidate = None
            candidate_streak = 0
            
        final_states.append(current_stable)
        
    return pd.Series(final_states, index=states_series.index)

def calculate_lag_penalty(last_obs_date, penalty_start=45, decay_rate=0.01, freq="monthly"):
    """
    Calculates weight multiplier based on data age and frequency.
    Weekly data needs to be fresher (e.g. 14 days) than Monthly data (e.g. 60 days).
    """
    if pd.isna(last_obs_date):
        return 0.0 # No data, no weight
        
    age_days = (datetime.now() - last_obs_date).days
    
    # Dynamic Threshold based on Frequency
    if freq == "weekly":
        threshold = 14
    else:
        # Monthly or others can afford a longer lag (reporting delay)
        threshold = 60
    
    if age_days <= threshold:
        return 1.0
    
    overdue = age_days - threshold
    penalty = overdue * decay_rate
    weight_factor = max(0.0, 1.0 - penalty)
    return weight_factor

def process_wave(wave_name, config, evds_client, external_data, cds_history, cpi_series=None, global_settings=None):
    print(f"\n--- Processing Wave: {wave_name} ---")
    
    series_config = config.get("series", {})
    all_codes = []
    for meta in series_config.values():
        c = meta.get("code")
        if isinstance(c, list): all_codes.extend(c)
        elif c: all_codes.append(c)
            
    raw_df = fetch_data(evds_client, all_codes)
    raw_df = clean_evds_df(raw_df)

    monthly_series_dict = {}
    last_obs_info = {}
    missing_series = []
    weight_penalties = {}
    
    # Lag Penalty Settings
    if global_settings is None: global_settings = {}
    LAG_START = global_settings.get("lag_penalty_start_days", 45)
    LAG_DECAY = global_settings.get("lag_decay_rate_daily", 0.01)

    for key, meta in series_config.items():
        codes = meta.get("code")
        if not isinstance(codes, list): codes = [codes]
        
        # 1. External Data Check
        ext_found = False
        series_s = None
        obs_date = None
        
        for c in codes:
            if c == "EXT_CDS":
                if cds_history is not None and not cds_history.empty:
                    series_s = cds_history
                    obs_date = cds_history.index[-1]
                    ext_found = True
                    break
                elif c in external_data:
                    ext_info = external_data[c]
                    val = ext_info.get("value")
                    dt = ext_info.get("date")
                    if val is not None and dt:
                        idx = pd.to_datetime([dt])
                        series_s = pd.Series([val], index=idx)
                        obs_date = idx[0]
                        ext_found = True
                        break
        
        # 2. EVDS Data Check
        if not ext_found:
            col_name = None
            if not raw_df.empty:
                for c in codes:
                    found = find_column_for_code(raw_df.columns, c)
                    if found and not raw_df[found].dropna().empty:
                        col_name = found
                        break
            
            if col_name:
                series_s = raw_df[col_name].dropna().sort_index()
                obs_date = series_s.index[-1]
        
        if series_s is None:
            logger.warning(f"Series {key} missing (tried {codes})")
            missing_series.append(key)
            continue
            
        # 3. Processing
        freq = meta.get("freq", "monthly")
        agg_method = meta.get("agg_method", "last")
        daily_agg = meta.get("daily_agg")
        
        if freq == "weekly" and "agg_method" not in meta:
             agg_method = "sum"

        monthly_s = aggregate_series_to_monthly(series_s, freq, agg_method, daily_agg)
        
        # 4. Lag Penalty Calculation
        w_factor = calculate_lag_penalty(obs_date, LAG_START, LAG_DECAY, freq=freq)
        weight_penalties[key] = w_factor
        
        last_obs_info[key] = {
            "date": obs_date, 
            "freq": freq, 
            "weight_factor": w_factor
        }

        # 5. Transformations
        trans_type = meta.get("transform", "raw")
        
        if trans_type == "real_yoy":
            if cpi_series is not None:
                t_s = calculate_real_yoy(monthly_s, cpi_series)
            else:
                logger.error(f"Cannot calc real_yoy for {key}: CPI series missing.")
                t_s = pd.Series(dtype=float) # Fail safe
        elif trans_type == "real_spread":
            if cpi_series is not None:
                cpi_yoy = cpi_series.pct_change(periods=12) * 100
                common = monthly_s.index.intersection(cpi_yoy.index)
                if not common.empty:
                    t_s = monthly_s.loc[common] - cpi_yoy.loc[common]
                else:
                    t_s = pd.Series(dtype=float)
            else:
                logger.error(f"Cannot calc real_spread for {key}: CPI series missing.")
                t_s = pd.Series(dtype=float)
        elif trans_type == "mom%":
            t_s = monthly_s.pct_change(fill_method=None) * 100
        elif trans_type == "yoy%":
            t_s = monthly_s.pct_change(periods=12, fill_method=None) * 100
        elif trans_type == "log_return":
            t_s = np.log(monthly_s).diff()
        elif trans_type == "diff":
            t_s = monthly_s.diff()
        elif trans_type == "abs_change":
            t_s = monthly_s.diff().abs()
        else:
            t_s = monthly_s
            
        monthly_series_dict[key] = t_s

    # Coverage Check
    expected = len(series_config)
    available = len(monthly_series_dict)
    coverage = available / expected if expected > 0 else 0
    min_cov = config.get("min_coverage", 0.7)
    
    if coverage < min_cov:
        logger.warning(f"Coverage {coverage:.2f} < {min_cov}. Marking {wave_name} NOT_AVAILABLE.")
        return {"status": "NOT_AVAILABLE", "coverage": coverage, "missing": missing_series}

    if not monthly_series_dict:
        return None
        
    transformed_df = pd.DataFrame(monthly_series_dict)
    
    # Z-Score Calculation
    z_df = pd.DataFrame(index=transformed_df.index)
    winsor = config.get("winsor", [0.01, 0.99])
    z_win = config.get("z_window", 36)
    
    for col in transformed_df.columns:
        w_s = winsorize_series(transformed_df[col], winsor[0], winsor[1])
        z_df[col] = calculate_z_score(w_s, window=z_win)

    # Weighted Aggregation with Lag Penalty
    avail_keys = list(z_df.columns)
    
    # Base Weights
    base_weights = [series_config[k].get("weight", 1.0) for k in avail_keys]
    
    # Apply Penalty Factors
    penalty_factors = [weight_penalties.get(k, 1.0) for k in avail_keys]
    
    final_weights = np.array(base_weights) * np.array(penalty_factors)
    
    # Normalize weights to sum to 1
    if final_weights.sum() > 0: 
        final_weights /= final_weights.sum()
    else:
        # If all weights decayed to 0 (very old data), return None or Neutral
        logger.warning(f"All data for {wave_name} is too old (Weights=0).")
        return {"status": "STALE_DATA", "coverage": coverage, "missing": []}
        
    wave_raw = (z_df * final_weights).sum(axis=1, min_count=1)
    
    # Mapping
    map_meth = config.get("map_method", "rolling_min_max")
    map_win = config.get("map_window", 120)
    
    if map_meth == "logistic":
        wave_norm = normalize_logistic(wave_raw, a=config.get("logistic_params", {}).get("a", 0.8))
    else:
        wave_norm = normalize_min_max(wave_raw, window=map_win)
        
    wave_final = wave_norm.ewm(alpha=config.get("smoothing_alpha", 0.2)).mean()
    
    # State Determination
    thresholds = config.get("thresholds", {"falling": 0.4, "neutral": 0.6, "rising": 0.8})
    raw_states = wave_final.apply(lambda x: get_state(x, thresholds))
    final_states = apply_hysteresis(raw_states, required_months=config.get("hysteresis_months", 2))
    
    result_df = pd.DataFrame({"Score": wave_final, "State": final_states})
    valid_idx = result_df['Score'].last_valid_index()
    if valid_idx is None: return None
    
    current_vals = transformed_df.loc[valid_idx] if valid_idx in transformed_df.index else pd.Series()
    metrics_report = {}
    
    for k in avail_keys:
        info = last_obs_info.get(k, {})
        w_pen = info.get("weight_factor", 1.0)
        
        metrics_report[k] = {
            "value": current_vals.get(k, np.nan),
            "last_obs": info.get("date", pd.NaT),
            "freq": info.get("freq", "monthly"),
            "unit": series_config[k].get("unit", ""),
            "lag_penalty": w_pen
        }

    return {
        "status": "OK",
        "df": result_df,
        "latest_date": valid_idx,
        "latest_state": result_df.loc[valid_idx, 'State'],
        "latest_score": result_df.loc[valid_idx, 'Score'],
        "metrics": metrics_report,
        "coverage": coverage,
        "missing": missing_series
    }

def fetch_cpi_global(evds, cpi_code, start_date=DEFAULT_START):
    """Fetches and prepares the global CPI series for Real adjustments."""
    if not cpi_code: return None
    logger.info(f"Fetching Global CPI Reference: {cpi_code}")
    
    df = fetch_data(evds, [cpi_code], start_date=start_date)
    df = clean_evds_df(df)
    
    if df.empty:
        logger.error("Global CPI fetch failed.")
        return None
        
    col = find_column_for_code(df.columns, cpi_code)
    if not col: return None
    
    # CPI is an Index, we need it as a Monthly Series aligned to end-of-month
    cpi_s = df[col].dropna().resample('M').last()
    return cpi_s

def generate_llm_json(results):
    """
    Formats the pipeline results into a structured JSON for LLM consumption.
    """
    json_output = {
        "META": {
            "Rapor_Tarihi": date.today().strftime("%Y-%m-%d"),
            "Sistem_Versiyonu": "2.1 (Robust)",
            "Genel_Guven_Skoru": 95 
        },
        "DALGALAR": []
    }
    
    # Wave Metadata for LLM Context
    wave_meta = {
        "LD": {"Tanim": "Reel Likidite", "Yorum_Ipucu": "Rising = BIST Pozitif"},
        "IRD": {"Tanim": "Reel Mevduat Faizi", "Yorum_Ipucu": "High = BIST Negatif (Alternatif Maliyet)"},
        "RPD": {"Tanim": "Risk Primi (CDS)", "Yorum_Ipucu": "Falling = BIST Pozitif"},
        "INFD": {"Tanim": "Enflasyon Trendi", "Yorum_Ipucu": "Falling = Tahvil Pozitif"},
        "FXD": {"Tanim": "Kur Baskisi", "Yorum_Ipucu": "Neutral/Falling = Stabilite"},
        "FLO": {"Tanim": "Yabanci Fon Akisi", "Yorum_Ipucu": "Rising = BIST Pozitif"}
    }

    for wave, res in results.items():
        if res.get("status") != "OK":
            json_output["DALGALAR"].append({
                "Durum": "NOT_AVAILABLE",
                "Hata": f"Coverage: {res.get('coverage',0):.2f}"
            })
            continue
            
        wave_data = {
            "Tanim": wave_meta.get(wave, {}).get("Tanim", ""),
            "Durum": res['latest_state'],
            "Skor": round(res['latest_score'], 2),
            "Yorum_Ipucu": wave_meta.get(wave, {}).get("Yorum_Ipucu", ""),
            "Bilesenler": {}
        }
        
        # Add components
        for k, info in res['metrics'].items():
            val = info['value']
            unit = info['unit']
            # Format value nicely
            if pd.notna(val):
                val_str = f"{val:.2f} {unit}"
            else:
                val_str = "NaN"
                
            # Check lag
            if info.get('lag_penalty', 1.0) < 1.0:
                val_str += " (OLD)"
                
            wave_data["Bilesenler"][k] = val_str
            
        json_output["DALGALAR"].append(wave_data)
        
    return json_output

def main():
    print("Initializing Macro Waves Pipeline v2.0 (Real-Adjustment Enabled)...")
    
    try:
        evds = evdsAPI(API_KEY)
    except Exception as e:
        logger.error(f"Failed to init EVDS: {e}")
        return

    config = load_config()
    external_data = load_external_data()
    cds_history = load_cds_history()
    
    # 1. Fetch Global Settings & CPI
    glob_sett = config.get("global_settings", {})
    cpi_code = glob_sett.get("cpi_code", "TP.FE.OKTG01")
    
    cpi_series = fetch_cpi_global(evds, cpi_code)
    if cpi_series is None:
        logger.warning("CRITICAL: CPI Data not found. 'real_yoy' calculations will fail.")
    
    results = {}
    
    for wave_key, wave_conf in config.items():
        if wave_key == "global_settings": continue
        
        res = process_wave(
            wave_key, 
            wave_conf, 
            evds, 
            external_data, 
            cds_history,
            cpi_series=cpi_series,
            global_settings=glob_sett
        )
        if res: results[wave_key] = res

    print("\n\n" + "="*100)
    print("MACRO WAVES REPORT v2.0 (Robust)")
    print("="*100)
    
    report_lines = []
    
    for wave, res in results.items():
        status = res.get("status")
        
        if status != "OK":
            line = f"{wave}: {status} (Coverage: {res.get('coverage',0):.0%} - Missing: {res.get('missing', [])})"
            report_lines.append(line)
            print(line)
            continue
            
        score = res['latest_score']
        state = res['latest_state']
        date_str = res['latest_date'].strftime('%Y-%m')
        
        metric_parts = []
        for k, info in res['metrics'].items():
            val = info['value']
            obs_date = info['last_obs']
            unit = info['unit']
            w_pen = info['lag_penalty']
            
            val_str = f"{val:.2f}{unit}" if pd.notna(val) else "NaN"
            obs_str = obs_date.strftime('%Y-%m') if pd.notna(obs_date) else "N/A"
            
            # Warn if penalty applied
            pen_str = ""
            if w_pen < 1.0:
                pen_str = f" [OLD-W:{w_pen:.2f}]"
            
            metric_parts.append(f"{k}={val_str}{pen_str}")
            
        metric_str = " | ".join(metric_parts)
        
        line = f"{wave:<4} ({date_str}): {state:<8} (Score: {score:.2f}) >> {metric_str}"
        report_lines.append(line)
        print(line)

    print("\n--- LLM One-Liner ---")
    print(" || ".join(report_lines))
    
    # Generate and Save JSON for LLM
    llm_data = generate_llm_json(results)
    
    print("\n--- LLM JSON START ---")
    print(json.dumps(llm_data, indent=2, ensure_ascii=False))
    print("--- LLM JSON END ---")
    
    with open("macro_analysis.json", "w", encoding="utf-8") as f:
        json.dump(llm_data, f, indent=2, ensure_ascii=False)
        
    print("="*100)

if __name__ == "__main__":
    main()

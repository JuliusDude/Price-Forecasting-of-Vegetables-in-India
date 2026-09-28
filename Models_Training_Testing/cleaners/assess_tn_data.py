import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
Data Assessment Script — TN Vegetable Price Data
Checks completeness, gaps, and extrapolation feasibility for all 4 vegetables.
Output goes into: f:\Project\TNAU\AI-MAKE\
"""

import os
import pandas as pd
import numpy as np

TN_DIR   = r"f:\Project\TNAU\Data Sets\AGMARKET\TN-DATAAVG"
NAT_DIR  = r"f:\Project\TNAU\Data Sets\AGMARKET\NationalAVG"
AP_DIR   = r"f:\Project\TNAU\Data Sets\AGMARKET\AP\Cleaned"
KAR_DIR  = r"f:\Project\TNAU\Data Sets\AGMARKET\Karnataka\Cleaned"

VEGS = ["tomato", "onion", "potato", "brinjal"]

TN_FILES  = {v: os.path.join(TN_DIR,  f"{v}21_26.csv")    for v in VEGS}
NAT_NAME_MAP = {
    "tomato":  "N_tomato21_26.csv",
    "onion":   "N_onion21_26.csv",
    "potato":  "N_potatoes21_26.csv",
    "brinjal": "N_brinjal21_26.csv",
}
NAT_FILES = {v: os.path.join(NAT_DIR, NAT_NAME_MAP[v]) for v in VEGS}

# AP files have different naming
AP_MAP  = {
    "tomato":  "AP_Tomato_raw_data.csv",
    "onion":   "AP_Onion_raw_data.csv",
    "potato":  "AP_Potato_raw_data.csv",
    "brinjal": "AP_Brinjal_raw_data.csv",
}
KAR_MAP = {
    "tomato":  "Kar_tomato_raw_data.csv",
    "onion":   "Kar_Onion_raw_data.csv",
    "potato":  "Kar_Potato_raw_data.csv",
    "brinjal": "Kar_Brinjal_raw_data.csv",
}
AP_DIR_RAW  = r"f:\Project\TNAU\Data Sets\AGMARKET\AP"
KAR_DIR_RAW = r"f:\Project\TNAU\Data Sets\AGMARKET\Karnataka"


def load_simple_csv(path, date_col="date"):
    """Load a 3-column CSV: date, arrivals, price."""
    try:
        df = pd.read_csv(path)
        df[date_col] = pd.to_datetime(df[date_col], dayfirst=True, errors="coerce")
        df = df.dropna(subset=[date_col])
        df = df.sort_values(date_col).reset_index(drop=True)
        return df
    except Exception as e:
        print(f"  [WARN] Could not load {path}: {e}")
        return pd.DataFrame()


def load_state_raw(path):
    """Load AP/Karnataka multi-column raw CSV and extract date+price."""
    try:
        df = pd.read_csv(path, header=None)
        # Detect header vs no header
        if df.iloc[0].astype(str).str.contains("Date|date|State|Commodity", case=False).any():
            df = pd.read_csv(path)
        # Try to find date & modal price columns
        cols = [str(c).lower() for c in df.columns]
        date_col   = next((c for c in df.columns if "date" in str(c).lower()), None)
        price_col  = next((c for c in df.columns if "modal" in str(c).lower() or "price" in str(c).lower()), None)
        arr_col    = next((c for c in df.columns if "arrival" in str(c).lower() or "quantity" in str(c).lower()), None)

        if date_col is None or price_col is None:
            return pd.DataFrame()

        out = pd.DataFrame()
        out["date"]     = pd.to_datetime(df[date_col], dayfirst=True, errors="coerce")
        out["price"]    = pd.to_numeric(df[price_col], errors="coerce")
        if arr_col:
            out["arrivals"] = pd.to_numeric(df[arr_col], errors="coerce")
        out = out.dropna(subset=["date", "price"])
        out = out.sort_values("date").reset_index(drop=True)
        return out
    except Exception as e:
        print(f"  [WARN] Could not load {path}: {e}")
        return pd.DataFrame()


def gap_analysis(df, date_col="date"):
    """Return gap statistics for a dataframe with a daily time-series."""
    if df.empty:
        return {}
    full_range = pd.date_range(df[date_col].min(), df[date_col].max(), freq="D")
    n_full     = len(full_range)
    n_actual   = len(df)
    n_missing  = n_full - n_actual
    pct_miss   = (n_missing / n_full) * 100

    # Reindex and find gaps
    ts = df.set_index(date_col)["price"].reindex(full_range)
    is_missing = ts.isna()

    # Consecutive gap lengths
    gap_lengths = []
    cur = 0
    for v in is_missing:
        if v:
            cur += 1
        else:
            if cur > 0:
                gap_lengths.append(cur)
            cur = 0
    if cur > 0:
        gap_lengths.append(cur)

    # Yearly breakdown
    yearly = {}
    for yr in range(2021, 2027):
        yr_range = pd.date_range(f"{yr}-01-01", f"{yr}-12-31", freq="D")
        yr_range = yr_range[yr_range.isin(full_range)]
        yr_actual = ts[ts.index.year == yr].notna().sum()
        yr_total  = (ts.index.year == yr).sum()
        if yr_total > 0:
            yearly[yr] = {
                "records": int(yr_actual),
                "expected": int(yr_total),
                "missing_pct": round((1 - yr_actual / yr_total) * 100, 1),
            }

    return {
        "total_records": n_actual,
        "date_start": df[date_col].min().date(),
        "date_end":   df[date_col].max().date(),
        "n_full_days": n_full,
        "n_missing":  n_missing,
        "pct_missing": round(pct_miss, 1),
        "max_gap_days":   max(gap_lengths) if gap_lengths else 0,
        "mean_gap_days":  round(np.mean(gap_lengths), 1) if gap_lengths else 0,
        "n_gaps":         len(gap_lengths),
        "price_min":  round(df["price"].min(), 2),
        "price_max":  round(df["price"].max(), 2),
        "price_mean": round(df["price"].mean(), 2),
        "price_std":  round(df["price"].std(), 2),
        "yearly":     yearly,
    }


def correlation_with_national(tn_df, nat_df, veg):
    """Pearson correlation of TN prices vs National prices on common dates."""
    if tn_df.empty or nat_df.empty:
        return None
    merged = pd.merge(
        tn_df.rename(columns={"price": "tn_price"})[["date", "tn_price"]],
        nat_df.rename(columns={"price": "nat_price"})[["date", "nat_price"]],
        on="date", how="inner"
    )
    if len(merged) < 10:
        return None
    return round(merged["tn_price"].corr(merged["nat_price"]), 4)


def print_report(results):
    DIVIDER = "=" * 70
    SUBDIV  = "-" * 70

    print(DIVIDER)
    print("  TN VEGETABLE DATA ASSESSMENT REPORT")
    print(DIVIDER)

    for veg, data in results.items():
        print(f"\n{'#'*4}  {veg.upper()}  {'#'*4}")
        
        # TN
        tn = data["TN"]
        if tn:
            print(f"\n  [TN State]  {tn['date_start']} -> {tn['date_end']}")
            print(f"    Records       : {tn['total_records']} of {tn['n_full_days']} expected")
            print(f"    Missing       : {tn['n_missing']} days ({tn['pct_missing']}%)")
            print(f"    Gaps          : {tn['n_gaps']} gaps  |  Longest: {tn['max_gap_days']} days  |  Avg: {tn['mean_gap_days']} days")
            print(f"    Price range   : Rs {tn['price_min']} – {tn['price_max']}  (mean {tn['price_mean']}, std {tn['price_std']})")
            print(f"    Year-by-year:")
            for yr, ydata in tn["yearly"].items():
                bar_fill = int((1 - ydata['missing_pct']/100) * 20)
                bar = "█" * bar_fill + "░" * (20 - bar_fill)
                print(f"      {yr}: [{bar}] {ydata['records']}/{ydata['expected']} ({ydata['missing_pct']}% missing)")
        else:
            print("  [TN] No data loaded.")

        # National
        nat = data["National"]
        if nat:
            print(f"\n  [National]  {nat['date_start']} -> {nat['date_end']}")
            print(f"    Records       : {nat['total_records']} of {nat['n_full_days']} expected")
            print(f"    Missing       : {nat['n_missing']} days ({nat['pct_missing']}%)")
        else:
            print("  [National] No data loaded.")

        # AP & Karnataka
        for state in ["AP", "Karnataka"]:
            sdata = data.get(state)
            if sdata:
                print(f"\n  [{state}]  {sdata['date_start']} -> {sdata['date_end']}")
                print(f"    Records       : {sdata['total_records']} of {sdata['n_full_days']} expected ({sdata['pct_missing']}% missing)")
            else:
                print(f"  [{state}] No data / not loaded.")

        # Correlation
        corr = data.get("corr_tn_vs_national")
        print(f"\n  TN <-> National correlation : {corr if corr is not None else 'N/A'}")

        # Verdict
        print(f"\n  VERDICT: {data['verdict']}")
        print(SUBDIV)

    # Final ranking
    print("\n\n  EXTRAPOLATION FEASIBILITY RANKING (best to worst):")
    ranked = sorted(results.items(), key=lambda x: x[1].get("score", 0), reverse=True)
    for rank, (veg, data) in enumerate(ranked, 1):
        print(f"    {rank}. {veg.upper():10s}  Score: {data.get('score',0)}/100  ->  {data.get('extrapolation_method','?')}")
    print()


def score_vegetable(tn, nat, ap, kar, corr):
    """Score how extrapolatable TN data is (0–100)."""
    score = 0
    method_notes = []

    if tn is None:
        return 0, "No TN data available"

    # Penalise % missing heavily
    miss_pct = tn["pct_missing"]
    score += max(0, 50 - miss_pct)          # up to 50 pts for completeness

    # Bonus for short longest gap (easier to interpolate)
    if tn["max_gap_days"] <= 7:
        score += 15
        method_notes.append("short gaps -> linear/spline interpolation")
    elif tn["max_gap_days"] <= 30:
        score += 8
        method_notes.append("moderate gaps -> seasonal interpolation")
    else:
        score += 2
        method_notes.append("long gaps -> national/state imputation needed")

    # Bonus if national data exists and is correlated
    if nat and nat["pct_missing"] < 5:
        score += 10
        if corr and abs(corr) > 0.8:
            score += 15
            method_notes.append("strong national correlation -> use national as reference")
        elif corr and abs(corr) > 0.5:
            score += 7
            method_notes.append("moderate national correlation")

    # Bonus if AP or Karnataka data available
    if ap and ap["pct_missing"] < 20:
        score += 5
        method_notes.append("AP state data available as backup")
    if kar and kar["pct_missing"] < 20:
        score += 5
        method_notes.append("Karnataka data available as backup")

    method = " | ".join(method_notes) if method_notes else "manual review needed"
    return min(100, round(score)), method


def main():
    results = {}

    for veg in VEGS:
        print(f"Loading {veg}...")
        tn_df  = load_simple_csv(TN_FILES[veg])
        nat_df = load_simple_csv(NAT_FILES[veg])

        ap_path  = os.path.join(AP_DIR_RAW, AP_MAP[veg])
        kar_path = os.path.join(KAR_DIR_RAW, KAR_MAP[veg])
        ap_df   = load_state_raw(ap_path)
        kar_df  = load_state_raw(kar_path)

        tn_stats  = gap_analysis(tn_df)  if not tn_df.empty  else None
        nat_stats = gap_analysis(nat_df) if not nat_df.empty else None
        ap_stats  = gap_analysis(ap_df)  if not ap_df.empty  else None
        kar_stats = gap_analysis(kar_df) if not kar_df.empty else None

        corr = correlation_with_national(tn_df, nat_df, veg)

        score, method = score_vegetable(tn_stats, nat_stats, ap_stats, kar_stats, corr)

        # Build verdict
        if score >= 70:
            verdict = f"GOOD — suitable for modelling with minor cleaning (score {score})"
        elif score >= 45:
            verdict = f"MODERATE — usable with careful imputation (score {score})"
        else:
            verdict = f"POOR — heavy missing data, extrapolation from national/state needed (score {score})"

        results[veg] = {
            "TN": tn_stats,
            "National": nat_stats,
            "AP": ap_stats,
            "Karnataka": kar_stats,
            "corr_tn_vs_national": corr,
            "score": score,
            "extrapolation_method": method,
            "verdict": verdict,
        }

    print_report(results)

    # Save summary CSV
    os.makedirs(r"f:\Project\TNAU\AI-MAKE", exist_ok=True)
    rows = []
    for veg, data in results.items():
        tn = data["TN"] or {}
        rows.append({
            "vegetable": veg,
            "tn_records": tn.get("total_records", 0),
            "tn_expected_days": tn.get("n_full_days", 0),
            "tn_missing_pct": tn.get("pct_missing", 100),
            "tn_max_gap_days": tn.get("max_gap_days", 0),
            "tn_n_gaps": tn.get("n_gaps", 0),
            "corr_tn_national": data.get("corr_tn_vs_national"),
            "extrapolation_score": data["score"],
            "recommended_method": data["extrapolation_method"],
            "verdict": data["verdict"],
        })
    summary_df = pd.DataFrame(rows)
    out_path = r"f:\Project\TNAU\AI-MAKE\tn_data_assessment.csv"
    summary_df.to_csv(out_path, index=False)
    print(f"\n[Saved] Assessment CSV -> {out_path}")


if __name__ == "__main__":
    main()

import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
clean_tn_data.py
================
Reads the TN AGMARKET modal price data (TN-ModalPirce2126.csv) for the 4
vegetables, fills missing days, and writes model-ready CSVs to AI-MAKE/.

Strategy per vegetable (based on assessment):
  Potato  : 2.8% missing, short gaps (<= 2 days) -> linear interpolation only
  Brinjal : 25% missing, moderate gaps -> linear interp for short gaps (<= 7 days)
             + national-scaled imputation for longer gaps
  Tomato  : 27% missing, long gaps -> same hybrid strategy as brinjal
  Onion   : 30% missing, long gaps -> same hybrid strategy, then flag imputed rows

Output columns: date, arrivals, price, imputed (bool), impute_method (str)

All output goes to: f:\Project\TNAU\AI-MAKE\cleaned\
"""

import os
import pandas as pd
import numpy as np
from scipy.interpolate import interp1d

# ── Paths ────────────────────────────────────────────────────────────────────
TN_SOURCE   = r"f:\Project\TNAU\Data Sets\AGMARKET\TN-ModalPirce2126.csv"
NAT_DIR     = r"f:\Project\TNAU\Data Sets\AGMARKET\NationalAVG"
OUT_DIR     = r"f:\Project\TNAU\AI-MAKE\cleaned"

NAT_FILES = {
    "tomato":  os.path.join(NAT_DIR, "N_tomato21_26.csv"),
    "onion":   os.path.join(NAT_DIR, "N_onion21_26.csv"),
    "potato":  os.path.join(NAT_DIR, "N_potatoes21_26.csv"),
    "brinjal": os.path.join(NAT_DIR, "N_brinjal21_26.csv"),
}

# Imputation threshold: gaps <= this use linear interpolation,
# longer gaps use national-scaled imputation
LINEAR_INTERP_MAX_DAYS = 7

# ── Helpers ──────────────────────────────────────────────────────────────────

def load_tn_source(path: str) -> pd.DataFrame:
    """Load TN-ModalPirce2126.csv, fix headers, return clean DataFrame."""
    df = pd.read_csv(path)
    df.columns = ["State", "CatGroup", "Commodity", "Date",
                  "Arrivals", "ArrUnit", "ModalPrice", "PriceUnit"]
    df = df.iloc[1:].reset_index(drop=True)           # drop header row
    df = df[df["Commodity"].notna() & (df["Commodity"] != "Commodity")]
    df["Date"]       = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df["ModalPrice"] = pd.to_numeric(df["ModalPrice"], errors="coerce")
    df["Arrivals"]   = pd.to_numeric(df["Arrivals"],   errors="coerce")
    df = df.dropna(subset=["Date", "ModalPrice"]).copy()
    return df


def load_national(path: str) -> pd.Series:
    """Load a national average CSV and return a price Series indexed by date."""
    df = pd.read_csv(path)
    df["date"]  = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = df.dropna(subset=["date", "price"])
    return df.set_index("date")["price"].sort_index()


def compute_ratio_series(tn_prices: pd.Series, nat_prices: pd.Series) -> pd.Series:
    """
    Compute a rolling 30-day median ratio TN/National on common observed dates.
    This is used to scale national prices into TN price space for long gaps.
    """
    common = tn_prices.index.intersection(nat_prices.index)
    ratio  = (tn_prices[common] / nat_prices[common]).replace([np.inf, -np.inf], np.nan).dropna()
    # Expand to full date index of national prices
    ratio_full = ratio.reindex(nat_prices.index)
    # Causal rolling median (no future look-ahead)
    ratio_smooth = (
        ratio_full
        .rolling(30, min_periods=1)
        .median()
        .ffill()
    )
    return ratio_smooth


def clean_vegetable(veg_name: str, tn_raw: pd.Series, nat_prices: pd.Series | None,
                    arrivals_raw: pd.Series) -> pd.DataFrame:
    """
    Fill missing daily price values for a single vegetable.
    Returns a DataFrame with columns: date, price, arrivals, imputed, impute_method
    """
    # Reindex to full daily range
    full_idx = pd.date_range(tn_raw.index.min(), tn_raw.index.max(), freq="D")
    ts       = tn_raw.reindex(full_idx)
    arr_ts   = arrivals_raw.reindex(full_idx)

    imputed       = pd.Series(False, index=full_idx)
    impute_method = pd.Series("observed", index=full_idx)

    missing_mask = ts.isna()
    if missing_mask.sum() == 0:
        # Nothing to impute
        df_out = pd.DataFrame({
            "date":          full_idx,
            "price":         ts.values,
            "arrivals":      arr_ts.values,
            "imputed":       False,
            "impute_method": "observed",
        })
        return df_out.reset_index(drop=True)

    # ── Step 1: Identify contiguous gap blocks ──────────────────────────────
    gap_starts, gap_ends = [], []
    in_gap = False
    for i, missing in enumerate(missing_mask):
        if missing and not in_gap:
            gap_starts.append(i)
            in_gap = True
        elif not missing and in_gap:
            gap_ends.append(i - 1)
            in_gap = False
    if in_gap:
        gap_ends.append(len(missing_mask) - 1)

    # ── Step 2: Compute national scaling ratio ──────────────────────────────
    if nat_prices is not None:
        ratio_series = compute_ratio_series(ts.dropna(), nat_prices)
    else:
        ratio_series = None

    # ── Step 3: Fill each gap ───────────────────────────────────────────────
    ts_filled = ts.copy()

    for gs, ge in zip(gap_starts, gap_ends):
        gap_len = ge - gs + 1
        left_i  = gs - 1
        right_i = ge + 1

        has_left  = left_i  >= 0
        has_right = right_i < len(full_idx)

        if gap_len <= LINEAR_INTERP_MAX_DAYS and has_left and has_right:
            # ── Linear interpolation ─────────────────────────────────────
            v_left  = ts_filled.iloc[left_i]
            v_right = ts_filled.iloc[right_i]
            for k in range(gap_len):
                frac = (k + 1) / (gap_len + 1)
                ts_filled.iloc[gs + k] = v_left + frac * (v_right - v_left)
            imputed.iloc[gs:ge+1]       = True
            impute_method.iloc[gs:ge+1] = "linear_interp"

        elif nat_prices is not None and ratio_series is not None:
            # ── National-scaled imputation ───────────────────────────────
            gap_dates = full_idx[gs:ge+1]
            nat_vals  = nat_prices.reindex(gap_dates).values
            ratios    = ratio_series.reindex(gap_dates).values
            imputed_vals = nat_vals * ratios

            # If national doesn't cover these dates, fall back to forward-fill
            if np.isnan(imputed_vals).all():
                if has_left:
                    ts_filled.iloc[gs:ge+1] = ts_filled.iloc[left_i]
                    impute_method.iloc[gs:ge+1] = "ffill_fallback"
                elif has_right:
                    ts_filled.iloc[gs:ge+1] = ts_filled.iloc[right_i]
                    impute_method.iloc[gs:ge+1] = "bfill_fallback"
            else:
                # Fill any NaN in imputed_vals with local interpolation
                imputed_vals = pd.Series(imputed_vals).interpolate(method="linear").values
                ts_filled.iloc[gs:ge+1] = imputed_vals
                impute_method.iloc[gs:ge+1] = "national_scaled"
            imputed.iloc[gs:ge+1] = True

        else:
            # ── Last resort: forward/backward fill ───────────────────────
            if has_left:
                ts_filled.iloc[gs:ge+1] = ts_filled.iloc[left_i]
                impute_method.iloc[gs:ge+1] = "ffill_fallback"
            elif has_right:
                ts_filled.iloc[gs:ge+1] = ts_filled.iloc[right_i]
                impute_method.iloc[gs:ge+1] = "bfill_fallback"
            imputed.iloc[gs:ge+1] = True

    # ── Step 4: Fill arrivals (simple forward/backward fill — less critical) ─
    arr_ts_filled = arr_ts.ffill().bfill()

    # ── Assemble output ──────────────────────────────────────────────────────
    df_out = pd.DataFrame({
        "date":          full_idx,
        "price":         ts_filled.values.round(2),
        "arrivals":      arr_ts_filled.values.round(4),
        "imputed":       imputed.values,
        "impute_method": impute_method.values,
    })
    return df_out.reset_index(drop=True)


def print_cleaning_summary(veg: str, df: pd.DataFrame):
    n_total    = len(df)
    n_obs      = (df["imputed"] == False).sum()
    n_imp      = df["imputed"].sum()
    method_cts = df[df["imputed"]]["impute_method"].value_counts().to_dict()
    print(f"\n  [{veg.upper()}]  {n_total} days total")
    print(f"    Observed       : {n_obs} ({100*n_obs/n_total:.1f}%)")
    print(f"    Imputed        : {n_imp} ({100*n_imp/n_total:.1f}%)")
    for mth, cnt in method_cts.items():
        print(f"      {mth:<25s}: {cnt}")
    print(f"    Price range    : {df['price'].min():.0f} – {df['price'].max():.0f}  (mean {df['price'].mean():.0f})")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    print("Loading TN source data...")
    tn_all = load_tn_source(TN_SOURCE)

    print("Loading national average data...")
    nat_data = {}
    for veg, path in NAT_FILES.items():
        try:
            nat_data[veg] = load_national(path)
            print(f"  {veg}: {len(nat_data[veg])} national records loaded")
        except Exception as e:
            print(f"  [WARN] {veg}: {e}")
            nat_data[veg] = None

    print("\n" + "="*60)
    print("  CLEANING TN DATA")
    print("="*60)

    summary_rows = []

    for veg in ["tomato", "onion", "potato", "brinjal"]:
        sub = tn_all[tn_all["Commodity"].str.lower() == veg].sort_values("Date")
        if sub.empty:
            print(f"\n  [{veg.upper()}] No data found — skipping.")
            continue

        tn_prices  = sub.set_index("Date")["ModalPrice"]
        tn_arr     = sub.set_index("Date")["Arrivals"]

        df_clean = clean_vegetable(
            veg_name   = veg,
            tn_raw     = tn_prices,
            nat_prices = nat_data.get(veg),
            arrivals_raw = tn_arr,
        )

        print_cleaning_summary(veg, df_clean)

        out_path = os.path.join(OUT_DIR, f"TN_{veg}_clean.csv")
        df_clean.to_csv(out_path, index=False)
        print(f"    Saved -> {out_path}")

        summary_rows.append({
            "vegetable":       veg,
            "total_days":      len(df_clean),
            "date_start":      df_clean["date"].min(),
            "date_end":        df_clean["date"].max(),
            "observed_count":  int((df_clean["imputed"] == False).sum()),
            "imputed_count":   int(df_clean["imputed"].sum()),
            "imputed_pct":     round(df_clean["imputed"].mean() * 100, 1),
            "price_min":       df_clean["price"].min(),
            "price_max":       df_clean["price"].max(),
            "price_mean":      round(df_clean["price"].mean(), 2),
        })

    # Save summary
    summary_df = pd.DataFrame(summary_rows)
    summary_path = os.path.join(OUT_DIR, "cleaning_summary.csv")
    summary_df.to_csv(summary_path, index=False)
    print(f"\n[Saved] Cleaning summary -> {summary_path}")
    print("\n" + "="*60)
    print("  CLEANING COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()

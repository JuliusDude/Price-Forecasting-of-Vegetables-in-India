import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
xgb_utils.py
============
Shared utilities for the XGBoost brinjal price forecasting project.
Handles data loading, feature engineering, metrics, and plot styling.

Drop-in parallel to grnn_utils.py — same folder layout, same CSV format.
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

# ── Directory layout ──────────────────────────────────────────────────────────

BASE_DIR   = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
MODEL_DIR  = BASE_DIR / "models"
DATA_DIR   = BASE_DIR / "data"

def ensure_dirs():
    for d in [OUTPUT_DIR, MODEL_DIR, DATA_DIR]:
        d.mkdir(parents=True, exist_ok=True)


# ── Dark-theme plot style (matches GRNN/ARIMA palette) ───────────────────────

STYLE = {
    "bg":       "#ffffff",
    "panel":    "#ffffff",
    "text":     "#000000",
    "subtext":  "#666666",
    "grid":     "#cccccc",
    "actual":   "#0066cc",   # blue   — actual prices
    "fitted":   "#ff6600",   # orange  — XGBoost fitted
    "forecast": "#0099ff",   # bright blue — forecast line
    "best":     "#009900",   # green  — highlights / final frame
    "imp":      "#ff9900",   # orange — feature importance bars
    "shap":     "#ff3366",   # red   — SHAP-style importance
}

def apply_style(fig, axes):
    """Apply dark theme to a figure and one or many axes."""
    fig.patch.set_facecolor(STYLE["bg"])
    ax_list = axes if hasattr(axes, "__iter__") else [axes]
    for ax in ax_list:
        ax.set_facecolor(STYLE["panel"])
        ax.tick_params(colors=STYLE["subtext"])
        ax.xaxis.label.set_color(STYLE["text"])
        ax.yaxis.label.set_color(STYLE["text"])
        for spine in ax.spines.values():
            spine.set_edgecolor(STYLE["grid"])
        ax.grid(True, color=STYLE["grid"], linewidth=0.5, alpha=0.6)


# ── Data loader ───────────────────────────────────────────────────────────────

def load_brinjal(csv_path: Path | None = None) -> pd.DataFrame:
    """
    Load Tamil Nadu (TN) Brinjal price data.

    Returns a DataFrame with columns:
        date (index, DatetimeIndex)
        price      — closing market price (Rs/Quintal)
        arrivals   — market arrivals (tonnes)   ← real data has this!

    If no CSV is found, synthetic data is generated (for testing only).

    ── TUNING NOTE ────────────────────────────────────────────────────────────
    If you have additional exogenous columns (e.g. rainfall, cold-storage
    stock, MSP), add them to the CSV and include them in build_features().
    XGBoost handles extra columns with almost no extra work.
    ──────────────────────────────────────────────────────────────────────────
    """
    default_csv = DATA_DIR / "brinjal21_26.csv" 
    target = csv_path or default_csv

    if target.exists():
        df = pd.read_csv(target, parse_dates=["date"])
        df["date"] = pd.to_datetime(df["date"], dayfirst=True)
        df = df.sort_values("date").set_index("date")

        # Normalise column names — handle both 'price' and 'price_rs_per_quintal'
        if "price_rs_per_quintal" in df.columns:
            df = df.rename(columns={"price_rs_per_quintal": "price"})

        # Forward-fill gaps (market holidays, weekends)
        df = df.asfreq("D").ffill()
        print(f"[data] Loaded {len(df)} days  "
              f"({df.index[0].date()} -> {df.index[-1].date()})")
    else:
        print("[data] No CSV found — generating synthetic data.")
        df = _synthetic_data()
        ensure_dirs()
        df.to_csv(default_csv)

    return df


def _synthetic_data() -> pd.DataFrame:
    """Fallback synthetic price generator (mirrors grnn_utils)."""
    rng   = np.random.default_rng(42)
    dates = pd.date_range("2024-01-01", "2026-03-31", freq="D")
    n     = len(dates)
    t     = np.arange(n) / 365.25
    base  = 2000 + np.linspace(0, 360, n)
    seas  = -300*np.sin(2*np.pi*t) - 150*np.sin(4*np.pi*t+0.5)
    noise = rng.normal(0, 45, n) + np.cumsum(rng.normal(0, 8, n))
    price = np.clip(base + seas + noise, 800, 5500)
    arr   = np.clip(30 + rng.normal(0, 8, n), 5, 100)
    df    = pd.DataFrame({"price": price, "arrivals": arr}, index=dates)
    df.index.name = "date"
    return df


def train_test_split(df: pd.DataFrame, train_frac: float = 0.80):
    """Split DataFrame preserving time order."""
    n     = len(df)
    split = int(n * train_frac)
    return df.iloc[:split].copy(), df.iloc[split:].copy()


# ── Feature engineering ───────────────────────────────────────────────────────

def build_features(df: pd.DataFrame, lags: list[int], roll_wins: list[int]) -> pd.DataFrame:
    """
    Build the feature matrix that XGBoost will train on.

    Each row = one trading day.
    Features added:
      • Lag prices          — price(t-k)  for k in lags
      • Rolling means       — mean price over last w days, for w in roll_wins
      • Rolling std         — price volatility over last w days
      • Calendar features   — day-of-week, day-of-month, month, quarter
      • Arrivals lags        — arrivals(t-1) and arrivals(t-7) if column exists
      • Price momentum      — 7-day and 14-day price change %

    ── TUNING NOTE ─────────────────────────────────────────────────────────────
    lags      : add longer lags (e.g. 30, 60) to capture monthly seasonality.
                Remove short lags (1, 2) if your data has gaps / noise.
    roll_wins : larger windows (e.g. 60, 90) smooth out trend; smaller
                windows (3, 5) capture sharp reversals.
    Calendar  : XGBoost can learn seasonal patterns from month/quarter alone,
                but adding a "harvest_season" binary flag (Apr-Jun, Oct-Dec)
                often gives a meaningful lift for Tamil Nadu (TN) brinjal data.
    ────────────────────────────────────────────────────────────────────────────
    """
    feat = df.copy()

    # ── Lag features ─────────────────────────────────────────────────────────
    for k in lags:
        # TUNE: extend lags list in train_xgb.py -> LAG_FEATURES
        feat[f"lag_{k}"] = feat["price"].shift(k)

    # ── Rolling statistics ────────────────────────────────────────────────────
    for w in roll_wins:
        # TUNE: extend roll_wins list in train_xgb.py -> ROLL_WINDOWS
        feat[f"roll_mean_{w}"] = feat["price"].shift(1).rolling(w).mean()
        feat[f"roll_std_{w}"]  = feat["price"].shift(1).rolling(w).std()

    # ── Price momentum ────────────────────────────────────────────────────────
    # TUNE: change the shift windows (7, 14) to capture different rhythms
    feat["momentum_7"]  = feat["price"].shift(1).pct_change(7)   * 100
    feat["momentum_14"] = feat["price"].shift(1).pct_change(14)  * 100

    # ── Calendar features ─────────────────────────────────────────────────────
    feat["dayofweek"]   = feat.index.dayofweek        # 0=Mon ... 6=Sun
    feat["dayofmonth"]  = feat.index.day
    feat["month"]       = feat.index.month
    feat["quarter"]     = feat.index.quarter
    # TUNE: add a harvest-season flag for Tamil Nadu (TN) brinjales:
    #   feat["harvest"] = feat.index.month.isin([4,5,6,10,11,12]).astype(int)

    # ── Arrivals features (if column present) ─────────────────────────────────
    if "arrivals" in feat.columns:
        # TUNE: add arrivals(t-3), arrivals(t-14) for more market-supply signal
        feat["arrivals_lag1"] = feat["arrivals"].shift(1)
        feat["arrivals_lag7"] = feat["arrivals"].shift(7)

    return feat


def get_feature_cols(df_feat: pd.DataFrame) -> list[str]:
    """Return only the engineered feature columns (drop raw price/arrivals)."""
    # TUNE: if you add new columns to build_features(), they are included
    #       automatically as long as they are not in this exclusion list.
    exclude = {"price", "arrivals"}
    return [c for c in df_feat.columns if c not in exclude]


# ── Metrics ───────────────────────────────────────────────────────────────────

def rmse(y_true, y_pred):
    return float(np.sqrt(np.mean((np.array(y_true) - np.array(y_pred)) ** 2)))

def mae(y_true, y_pred):
    return float(np.mean(np.abs(np.array(y_true) - np.array(y_pred))))

def mape(y_true, y_pred):
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)
    mask   = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)

def metrics_dict(y_true, y_pred) -> dict:
    return {
        "rmse": round(rmse(y_true, y_pred), 2),
        "mae":  round(mae(y_true, y_pred), 2),
        "mape": round(mape(y_true, y_pred), 2),
    }

import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
grnn_utils.py
=============
Shared utilities for the GRNN brinjal price forecasting project.
Mirrors arima_utils.py structure so both models coexist cleanly.
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime, timedelta
import random

# ── Paths ─────────────────────────────────────────────────────────────────────

BASE_DIR   = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
MODEL_DIR  = BASE_DIR / "models"
DATA_DIR   = BASE_DIR / "data"

def ensure_dirs():
    for d in [OUTPUT_DIR, MODEL_DIR, DATA_DIR]:
        d.mkdir(parents=True, exist_ok=True)


# ── Style (matches ARIMA dark theme) ─────────────────────────────────────────

STYLE = {
    "bg":       "#ffffff",
    "panel":    "#ffffff",
    "text":     "#000000",
    "subtext":  "#666666",
    "grid":     "#cccccc",
    "actual":   "#0066cc",   # blue  — actual prices
    "fitted":   "#ff6600",   # orange — GRNN fitted
    "forecast": "#0099ff",   # bright blue — forecast
    "best":     "#009900",   # green — highlights
    "sigma":    "#ff0000",   # red  — sigma band
}

def apply_style(fig, axes):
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


# ── Synthetic Tamil Nadu (TN) Brinjal data generator ───────────────────────────────────────────

def _generate_synthetic_brinjal_prices(
    start: str = "2024-01-01",
    end:   str = "2026-03-31",
    seed:  int = 42,
) -> pd.Series:
    """
    Generate realistic synthetic Tamil Nadu (TN) brinjal prices (Rs/Quintal).
    Incorporates:
      - Seasonal cycle (harvest dips Apr–Jun, Oct–Dec; peak Jul–Sep, Jan–Mar)
      - Long-term upward trend (~8% per year)
      - Weekly periodicity (markets close Sunday -> carried forward)
      - Random shocks (weather events, transport strikes)
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, end, freq="D")
    n = len(dates)

    # Base price
    base = 2000.0

    # Trend (slow upward)
    trend = np.linspace(0, base * 0.18, n)

    # Annual seasonality (two harvest seasons in Tamil Nadu)
    t = np.arange(n) / 365.25
    seasonal = (
        -300 * np.sin(2 * np.pi * t)               # main season
        - 150 * np.sin(4 * np.pi * t + 0.5)         # secondary
        + 80  * np.cos(6 * np.pi * t)               # minor fluctuation
    )

    # Weekly effect (prices dip slightly mid-week, rise before weekend)
    dow = np.array([d.weekday() for d in dates])
    weekly = np.where(dow < 2, 50, np.where(dow > 4, 30, -20))

    # Random walk component
    noise = rng.normal(0, 40, n)
    walk  = np.cumsum(rng.normal(0, 8, n))
    walk -= walk.mean()

    # Occasional price shocks
    shocks = np.zeros(n)
    shock_days = rng.choice(n, size=12, replace=False)
    for sd in shock_days:
        magnitude = rng.choice([-1, 1]) * rng.uniform(200, 600)
        decay_len = min(30, n - sd)
        shocks[sd:sd+decay_len] += magnitude * np.exp(-np.arange(decay_len) / 8)

    prices = base + trend + seasonal + weekly + noise + walk + shocks
    prices = np.clip(prices, 800, 5500)

    series = pd.Series(prices, index=dates, name="price_rs_per_quintal")
    series.index.name = "date"
    return series


# ── Data loader ───────────────────────────────────────────────────────────────

def load_brinjal(csv_path: Path | None = None) -> pd.Series:
    """
    Load Tamil Nadu (TN) Brinjal price series. If a CSV exists at csv_path (or
    data/brinjal21_26.csv), load it. Otherwise generate synthetic data.

    Expected CSV columns: date (DD-MM-YYYY), price
    """
    default_csv = DATA_DIR / "brinjal21_26.csv"
    target = csv_path or default_csv

    if target.exists():
        try:
            # First try with explicit format (DD-MM-YYYY)
            df = pd.read_csv(target, parse_dates=["date"], 
                            date_format="%d-%m-%Y", index_col="date")
        except Exception:
            # Fallback: try parsing as datetime with pandas inference
            df = pd.read_csv(target, parse_dates=["date"], index_col="date")
        
        # If index is still object type (strings), try manual parsing
        if df.index.dtype == 'object':
            df.index = pd.to_datetime(df.index, format="%d-%m-%Y", errors='coerce')
        
        # Handle any date parsing failures by filtering valid dates
        if df.index.isna().any():
            print(f"[data] Warning: {df.index.isna().sum()} rows with invalid dates removed")
            df = df[df.index.notna()]
        
        series = df["price"].sort_index()
        # Only forward-fill within the existing data (no gap-filling)
        series = series.ffill()
        print(f"[data] Loaded from {target}  ({len(series)} days)")
    else:
        print("[data] No CSV found — generating synthetic Tamil Nadu (TN) brinjal prices.")
        series = _generate_synthetic_brinjal_prices()
        # Save for reproducibility
        ensure_dirs()
        series.to_csv(default_csv, header=True)
        print(f"[data] Synthetic data saved -> {default_csv}")

    return series


def train_test_split(series: pd.Series, train_frac: float = 0.80):
    n = len(series)
    split = int(n * train_frac)
    return series.iloc[:split], series.iloc[split:]


# ── Metrics ───────────────────────────────────────────────────────────────────

def rmse(y_true, y_pred):
    return float(np.sqrt(np.mean((np.array(y_true) - np.array(y_pred)) ** 2)))

def mae(y_true, y_pred):
    return float(np.mean(np.abs(np.array(y_true) - np.array(y_pred))))

def mape(y_true, y_pred):
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)
    mask = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)

def metrics_dict(y_true, y_pred) -> dict:
    return {
        "rmse": round(rmse(y_true, y_pred), 2),
        "mae":  round(mae(y_true, y_pred), 2),
        "mape": round(mape(y_true, y_pred), 2),
    }

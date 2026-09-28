import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
arima_utils.py
==============
Shared data loading, preprocessing, and metric utilities
for the ARIMA brinjal price forecasting pipeline.
"""

import os
import warnings
import numpy as np
import pandas as pd
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent        # AI-MAKE/arima/
CLEAN_CSV   = BASE_DIR.parent / "cleaned" / "TN_brinjal_clean.csv"
OUTPUT_DIR  = BASE_DIR / "output"
MODEL_DIR   = BASE_DIR / "models"
FRAMES_DIR  = BASE_DIR / "output" / "frames"

# Price floor after outlier removal (Rs/Quintal)
PRICE_FLOOR = 1500


# ── Data Loading ──────────────────────────────────────────────────────────────

def load_brinjal(exclude_outliers: bool = True,
                exclude_imputed: bool = False) -> pd.Series:
    """
    Load cleaned TN brinjal price data as a daily-indexed Series.

    Parameters
    ----------
    exclude_outliers : remove rows flagged as price artefacts (Jun–Jul 2024)
    exclude_imputed  : optionally also remove interpolated/imputed rows

    Returns
    -------
    pd.Series with DatetimeIndex (daily frequency), name='price'
    """
    df = pd.read_csv(CLEAN_CSV, parse_dates=["date"])
    df = df.sort_values("date").set_index("date")

    if exclude_outliers:
        df = df[~df["outlier"]]
    if exclude_imputed:
        df = df[df["impute_method"] == "observed"]

    # Reindex to ensure continuous daily index, forward-fill any remaining gaps
    full_idx = pd.date_range(df.index.min(), df.index.max(), freq="D")
    series = df["price"].reindex(full_idx).ffill().bfill()
    series.name = "price"
    return series


def train_test_split(series: pd.Series,
                     test_size: float = 0.2) -> tuple[pd.Series, pd.Series]:
    """
    Chronological train/test split (no shuffling).
    Default: 80% train, 20% test.
    """
    n = len(series)
    split_idx = int(n * (1 - test_size))
    return series.iloc[:split_idx], series.iloc[split_idx:]


# ── Metrics ───────────────────────────────────────────────────────────────────

def rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def mae(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.mean(np.abs(actual - predicted)))


def mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    mask = actual != 0
    return float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100)


def metrics_dict(actual: np.ndarray, predicted: np.ndarray,
                 label: str = "") -> dict:
    return {
        "label":  label,
        "rmse":   round(rmse(actual, predicted), 2),
        "mae":    round(mae(actual, predicted), 2),
        "mape":   round(mape(actual, predicted), 2),
        "n":      len(actual),
    }


# ── Plot Style ────────────────────────────────────────────────────────────────

STYLE = {
    "bg":       "#ffffff",
    "panel":    "#ffffff",
    "grid":     "#cccccc",
    "text":     "#000000",
    "subtext":  "#666666",
    "actual":   "#0066cc",
    "fitted":   "#ff6600",
    "forecast": "#009900",
    "conf":     "#009900",
    "imputed":  "#ffcc00",
    "outlier":  "#ff0000",
    "best":     "#9900ff",
}

def apply_style(fig, ax_list):
    """Apply dark theme to figure and axes list."""
    import matplotlib
    fig.patch.set_facecolor(STYLE["bg"])
    for ax in (ax_list if hasattr(ax_list, '__iter__') else [ax_list]):
        ax.set_facecolor(STYLE["panel"])
        ax.tick_params(colors=STYLE["text"], labelsize=9)
        ax.xaxis.label.set_color(STYLE["text"])
        ax.yaxis.label.set_color(STYLE["text"])
        ax.title.set_color(STYLE["text"])
        for spine in ax.spines.values():
            spine.set_edgecolor(STYLE["grid"])
        ax.grid(True, color=STYLE["grid"], linewidth=0.5, alpha=0.7)
    return fig, ax_list


# ── Ensure directories exist ──────────────────────────────────────────────────

def ensure_dirs():
    for d in [OUTPUT_DIR, MODEL_DIR, FRAMES_DIR]:
        d.mkdir(parents=True, exist_ok=True)

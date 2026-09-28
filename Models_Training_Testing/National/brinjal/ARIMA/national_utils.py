import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
national_utils.py
=================
Utilities specific to the National Brinjal ARIMA model.
Imports shared plot style / metrics from parent arima_utils.py.

National data: NationalAVG/N_brinjal21_26.csv
  - 1946 days (2021-01-01 to 2026-04-30)
  - 0 missing days
  - Price range: Rs. 557 to 2316 / Quintal (national avg, lower than TN)
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path

# Resolve paths
THIS_DIR  = Path(__file__).resolve().parent          # arima/National/
ARIMA_DIR = THIS_DIR.parent                          # arima/
ROOT_DIR  = ARIMA_DIR.parent.parent                  # Project/TNAU/

# Add parent arima/ to sys.path so we can import arima_utils
if str(ARIMA_DIR) not in sys.path:
    sys.path.insert(0, str(ARIMA_DIR))

from arima_utils import STYLE, apply_style, metrics_dict, rmse, mae, mape  # noqa

# National data source (use Path so no backslash escape issues)
NAT_CSV  = THIS_DIR / "data" / "N_brinjal21_26.csv"

# Output dirs
OUTPUT_DIR = THIS_DIR / "output"
MODEL_DIR  = THIS_DIR / "models"
FRAMES_DIR = THIS_DIR / "output" / "frames"


def load_national_brinjal() -> pd.Series:
    """Load National Average brinjal price data (2021-2026), fully indexed daily."""
    df = pd.read_csv(NAT_CSV)
    df["date"]  = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = df.dropna(subset=["date", "price"]).sort_values("date")
    full_idx = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    series = df.set_index("date")["price"].reindex(full_idx).ffill().bfill()
    series.name = "price"
    return series


def train_test_split(series: pd.Series,
                     test_size: float = 0.2) -> tuple[pd.Series, pd.Series]:
    """Chronological 80/20 split."""
    n   = len(series)
    cut = int(n * (1 - test_size))
    return series.iloc[:cut], series.iloc[cut:]


def ensure_dirs() -> None:
    for d in [OUTPUT_DIR, MODEL_DIR, FRAMES_DIR]:
        d.mkdir(parents=True, exist_ok=True)

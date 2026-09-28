import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
flag_outliers.py
================
Adds an 'outlier' flag to cleaned CSVs for anomalous price periods.
Detected pattern: All 4 vegetables show near-zero prices in Jun–Jul 2024.
This is a likely data artefact / market closure in the source AGMARKET data.

Strategy:
  - Flag prices below a vegetable-specific floor as 'outlier'
  - Do NOT remove them — let the model handle via masking or robust loss
  - Save flagged CSVs back to AI-MAKE/cleaned/ (overwrite)
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import pandas as pd
import numpy as np
import os

CLEAN_DIR = r"f:\Project\TNAU\AI-MAKE\cleaned"

# Price floors (Rs/Quintal) — anything below is flagged as outlier
# Based on known minimum viable market prices for each crop in India
PRICE_FLOORS = {
    "tomato":  400,
    "onion":   600,
    "potato": 1500,
    "brinjal": 400,
}

for veg in ["tomato", "onion", "potato", "brinjal"]:
    path = os.path.join(CLEAN_DIR, f"TN_{veg}_clean.csv")
    df   = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])

    floor = PRICE_FLOORS[veg]
    df["outlier"] = df["price"] < floor

    n_out  = df["outlier"].sum()
    pct_out = n_out / len(df) * 100

    if n_out > 0:
        out_dates = df[df["outlier"]]["date"]
        print(f"{veg.upper():>8}: {n_out} outliers ({pct_out:.1f}%) | "
              f"range {out_dates.min().date()} to {out_dates.max().date()}")
    else:
        print(f"{veg.upper():>8}: 0 outliers")

    df.to_csv(path, index=False)
    print(f"          Saved (with outlier flag) -> {path}")

print("\nDone. Outliers flagged but NOT removed.")
print("Recommendation: exclude outlier=True rows during model training,")
print("or use robust loss functions (MAE / Huber) that down-weight them.")

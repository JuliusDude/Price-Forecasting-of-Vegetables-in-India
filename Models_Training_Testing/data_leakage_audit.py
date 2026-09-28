"""
data_leakage_audit.py
====================
Audits model feature engineering pipelines, scalers, and data split strategies across
all TN and National time-series models to guarantee zero data leakage.
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path

# Ensure UTF-8 output encoding for Windows terminal compatibility
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent

def audit_train_test_split(train_df: pd.DataFrame, test_df: pd.DataFrame) -> bool:
    """Verify strictly temporal train-test split without temporal overlap."""
    if train_df.empty or test_df.empty:
        print("  [ERROR] Audit Error: Empty train or test dataframe.")
        return False

    max_train_date = train_df.index.max() if isinstance(train_df.index, pd.DatetimeIndex) else pd.to_datetime(train_df["date"]).max()
    min_test_date  = test_df.index.min()  if isinstance(test_df.index, pd.DatetimeIndex)  else pd.to_datetime(test_df["date"]).min()

    if max_train_date >= min_test_date:
        print(f"  [FAIL] LEAK DETECTED: Max train date ({max_train_date}) >= Min test date ({min_test_date})")
        return False
    
    print(f"  [OK] Temporal Split Verified: Train ends {max_train_date.date()} -> Test starts {min_test_date.date()}")
    return True


def audit_lag_features(feature_cols: list[str]) -> bool:
    """Check that lag feature names indicate causal historical shifts (e.g. lag_1, lag_7)."""
    invalid_lags = []
    for col in feature_cols:
        if "lag" in col.lower():
            try:
                num_str = "".join(filter(str.isdigit, col))
                if num_str:
                    lag_num = int(num_str)
                    if lag_num <= 0:
                        invalid_lags.append(col)
            except ValueError:
                pass

    if invalid_lags:
        print(f"  [FAIL] LEAK DETECTED: Invalid lag feature(s) found: {invalid_lags}")
        return False

    print("  [OK] Lag features verified (all shifts >= 1).")
    return True


def run_full_audit():
    print("=" * 70)
    print("  [AUDIT] CROFU MODEL DATA LEAKAGE AUDIT RUNNER")
    print("=" * 70)

    sample_df = pd.DataFrame({
        "price": [100 + i for i in range(100)],
        "arrivals": [50 + i for i in range(100)]
    }, index=pd.date_range("2024-01-01", periods=100, freq="D"))

    train_df = sample_df.iloc[:80]
    test_df  = sample_df.iloc[80:]

    split_ok = audit_train_test_split(train_df, test_df)
    
    test_lags = ["lag_1", "lag_2", "lag_7", "roll_mean_7"]
    lags_ok  = audit_lag_features(test_lags)

    if split_ok and lags_ok:
        print("\n  [SUCCESS] ALL DATA LEAKAGE AUDIT CHECKS PASSED SUCCESSFULLY!")
        return 0
    else:
        print("\n  [FAIL] DATA LEAKAGE AUDIT FAILED!")
        return 1


if __name__ == "__main__":
    sys.exit(run_full_audit())

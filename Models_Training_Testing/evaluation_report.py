import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
evaluation_report.py
====================
Shared module for generating comprehensive model evaluation reports.

Generates both Training Reports and Testing Reports with the following metrics:
  - RMSE  (Root Mean Squared Error)
  - MAE   (Mean Absolute Error)
  - MAPE  (Mean Absolute Percentage Error)
  - R²    (Coefficient of Determination)
  - MedAE (Median Absolute Error)
  - MaxAE (Maximum Absolute Error)
  - RMSLE (Root Mean Squared Log Error)
  - Theil's U (Forecast Accuracy Relative to Naïve)

Reports are saved as .txt (human-readable) and .csv (machine-readable).

Usage (from any model's train/test script):
    from evaluation_report import generate_training_report, generate_testing_report
"""

import os
import sys
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime


# ══════════════════════════════════════════════════════════════════════════════
#  Core Metric Functions
# ══════════════════════════════════════════════════════════════════════════════

def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Root Mean Squared Error — penalises large errors."""
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Error — average magnitude of errors."""
    return float(np.mean(np.abs(y_true - y_pred)))


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Percentage Error — scale-independent accuracy."""
    mask = y_true != 0
    if mask.sum() == 0:
        return float("nan")
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def r_squared(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """R² (Coefficient of Determination) — proportion of variance explained.
    1.0 = perfect, 0.0 = same as predicting the mean, negative = worse than mean."""
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    if ss_tot == 0:
        return float("nan")
    return float(1.0 - ss_res / ss_tot)


def median_absolute_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Median Absolute Error — robust to outliers."""
    return float(np.median(np.abs(y_true - y_pred)))


def max_absolute_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Maximum Absolute Error — worst-case single prediction error."""
    return float(np.max(np.abs(y_true - y_pred)))


def rmsle(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Root Mean Squared Log Error — penalises under-predictions more.
    Only valid when all values are positive."""
    if np.any(y_true <= 0) or np.any(y_pred <= 0):
        return float("nan")
    return float(np.sqrt(np.mean((np.log1p(y_true) - np.log1p(y_pred)) ** 2)))


def theils_u(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Theil's U statistic — compares forecast accuracy against naïve forecast.
    < 1.0: model beats naïve (shifted-by-one), = 1.0: same, > 1.0: worse than naïve."""
    if len(y_true) < 2:
        return float("nan")
    # Naïve forecast: y_hat[t] = y_true[t-1]
    naive_pred = y_true[:-1]
    actual_trim = y_true[1:]
    pred_trim   = y_pred[1:]

    rmse_model = np.sqrt(np.mean((actual_trim - pred_trim) ** 2))
    rmse_naive = np.sqrt(np.mean((actual_trim - naive_pred) ** 2))
    if rmse_naive == 0:
        return float("nan")
    return float(rmse_model / rmse_naive)


def compute_all_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """Compute all evaluation metrics and return as an ordered dict."""
    y_true = np.asarray(y_true, dtype=np.float64).flatten()
    y_pred = np.asarray(y_pred, dtype=np.float64).flatten()

    # Remove NaN pairs
    mask = ~np.isnan(y_true) & ~np.isnan(y_pred)
    y_true, y_pred = y_true[mask], y_pred[mask]

    return {
        "RMSE":             round(rmse(y_true, y_pred), 4),
        "MAE":              round(mae(y_true, y_pred), 4),
        "MAPE (%)":         round(mape(y_true, y_pred), 4),
        "R²":               round(r_squared(y_true, y_pred), 6),
        "Median AE":        round(median_absolute_error(y_true, y_pred), 4),
        "Max AE":           round(max_absolute_error(y_true, y_pred), 4),
        "RMSLE":            round(rmsle(y_true, y_pred), 6),
        "Theil's U":        round(theils_u(y_true, y_pred), 6),
        "N_samples":        int(len(y_true)),
        "Mean Actual":      round(float(np.mean(y_true)), 4),
        "Mean Predicted":   round(float(np.mean(y_pred)), 4),
        "Std Actual":       round(float(np.std(y_true)), 4),
        "Std Predicted":    round(float(np.std(y_pred)), 4),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  Report Generators
# ══════════════════════════════════════════════════════════════════════════════

def _build_report_text(
    model_name: str,
    dataset_name: str,
    report_type: str,       # "Training" or "Testing"
    metrics: dict,
    hyperparams: dict | None = None,
    extra_info: dict | None = None,
    fold_metrics_df: pd.DataFrame | None = None,
) -> str:
    """Build a human-readable evaluation report string."""

    sep  = "=" * 72
    sep2 = "-" * 72
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = []
    lines.append(sep)
    lines.append(f"  {report_type.upper()} EVALUATION REPORT")
    lines.append(sep)
    lines.append(f"  Model       : {model_name}")
    lines.append(f"  Dataset     : {dataset_name}")
    lines.append(f"  Report Type : {report_type}")
    lines.append(f"  Generated   : {timestamp}")
    lines.append(sep)

    # ── Hyperparameters ──────────────────────────────────────────────────────
    if hyperparams:
        lines.append("")
        lines.append("  HYPERPARAMETERS / CONFIGURATION")
        lines.append(sep2)
        for k, v in hyperparams.items():
            lines.append(f"    {k:<30}: {v}")

    # ── Metrics ──────────────────────────────────────────────────────────────
    lines.append("")
    lines.append(f"  {report_type.upper()} METRICS")
    lines.append(sep2)
    for k, v in metrics.items():
        lines.append(f"    {k:<22}: {v}")

    # ── Metric Interpretations ───────────────────────────────────────────────
    lines.append("")
    lines.append("  METRIC INTERPRETATIONS")
    lines.append(sep2)
    lines.append(f"    RMSE         : {metrics.get('RMSE', 'N/A')} Rs/Quintal")
    lines.append(f"                   (Lower is better; penalises large errors heavily)")
    lines.append(f"    MAE          : {metrics.get('MAE', 'N/A')} Rs/Quintal")
    lines.append(f"                   (Average absolute deviation; easier to interpret)")
    lines.append(f"    MAPE         : {metrics.get('MAPE (%)', 'N/A')}%")
    lines.append(f"                   (Scale-free; <10% excellent, 10-20% good, >20% poor)")
    lines.append(f"    R²           : {metrics.get('R²', 'N/A')}")
    lines.append(f"                   (>0.9 excellent, 0.7-0.9 good, <0.7 needs improvement)")
    lines.append(f"    Theil's U    : {metrics.get('Theils U', metrics.get("Theil's U", 'N/A'))}")
    lines.append(f"                   (<1.0 = beats naïve forecast, >1.0 = worse than naïve)")

    # ── Fold-Level Metrics (for walk-forward tests) ──────────────────────────
    if fold_metrics_df is not None and len(fold_metrics_df) > 0:
        lines.append("")
        lines.append("  FOLD-LEVEL SUMMARY (Walk-Forward Validation)")
        lines.append(sep2)
        desc = fold_metrics_df.describe()
        lines.append(desc.to_string(float_format="%.4f"))

    # ── Extra Info ───────────────────────────────────────────────────────────
    if extra_info:
        lines.append("")
        lines.append("  ADDITIONAL INFORMATION")
        lines.append(sep2)
        for k, v in extra_info.items():
            lines.append(f"    {k:<30}: {v}")

    lines.append("")
    lines.append(sep)
    lines.append("  END OF REPORT")
    lines.append(sep)

    return "\n".join(lines)


def generate_training_report(
    output_dir: Path | str,
    model_name: str,
    dataset_name: str,
    y_true_train: np.ndarray,
    y_pred_train: np.ndarray,
    hyperparams: dict | None = None,
    extra_info: dict | None = None,
) -> dict:
    """
    Generate a comprehensive TRAINING evaluation report.

    Parameters
    ----------
    output_dir    : Directory to save report files
    model_name    : Name of the model (e.g. "ARIMA(2,1,2)")
    dataset_name  : Name of the dataset (e.g. "TN Potato")
    y_true_train  : Actual training values
    y_pred_train  : Predicted (fitted) training values
    hyperparams   : Dict of model hyperparameters
    extra_info    : Any additional info to include

    Returns
    -------
    dict of computed metrics
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    metrics = compute_all_metrics(y_true_train, y_pred_train)

    # Text report
    report_text = _build_report_text(
        model_name=model_name,
        dataset_name=dataset_name,
        report_type="Training",
        metrics=metrics,
        hyperparams=hyperparams,
        extra_info=extra_info,
    )
    txt_path = output_dir / "training_evaluation_report.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    # CSV report
    csv_path = output_dir / "training_evaluation_report.csv"
    pd.DataFrame([metrics]).to_csv(csv_path, index=False)

    print(f"  Training Report (txt) -> {txt_path}")
    print(f"  Training Report (csv) -> {csv_path}")

    return metrics


def generate_testing_report(
    output_dir: Path | str,
    model_name: str,
    dataset_name: str,
    y_true_test: np.ndarray,
    y_pred_test: np.ndarray,
    hyperparams: dict | None = None,
    extra_info: dict | None = None,
    fold_metrics_df: pd.DataFrame | None = None,
) -> dict:
    """
    Generate a comprehensive TESTING evaluation report.

    Parameters
    ----------
    output_dir      : Directory to save report files
    model_name      : Name of the model (e.g. "ARIMA(2,1,2)")
    dataset_name    : Name of the dataset (e.g. "TN Potato")
    y_true_test     : Actual test values
    y_pred_test     : Predicted test values
    hyperparams     : Dict of model hyperparameters
    extra_info      : Any additional info to include
    fold_metrics_df : DataFrame of per-fold metrics (from walk-forward validation)

    Returns
    -------
    dict of computed metrics
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    metrics = compute_all_metrics(y_true_test, y_pred_test)

    # Text report
    report_text = _build_report_text(
        model_name=model_name,
        dataset_name=dataset_name,
        report_type="Testing",
        metrics=metrics,
        hyperparams=hyperparams,
        extra_info=extra_info,
        fold_metrics_df=fold_metrics_df,
    )
    txt_path = output_dir / "testing_evaluation_report.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    # CSV report
    csv_path = output_dir / "testing_evaluation_report.csv"
    pd.DataFrame([metrics]).to_csv(csv_path, index=False)

    # Save fold-level metrics if provided
    if fold_metrics_df is not None and len(fold_metrics_df) > 0:
        folds_csv = output_dir / "testing_fold_metrics.csv"
        fold_metrics_df.to_csv(folds_csv, index=False)
        print(f"  Fold Metrics   (csv) -> {folds_csv}")

    print(f"  Testing Report (txt) -> {txt_path}")
    print(f"  Testing Report (csv) -> {csv_path}")

    return metrics


def generate_comparison_report(
    output_dir: Path | str,
    model_name: str,
    dataset_name: str,
    train_metrics: dict,
    test_metrics: dict,
    hyperparams: dict | None = None,
) -> None:
    """
    Generate a side-by-side Training vs Testing comparison report.
    Useful for detecting overfitting (train >> test performance gap).
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    sep  = "=" * 72
    sep2 = "-" * 72
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = []
    lines.append(sep)
    lines.append("  TRAIN vs TEST COMPARISON REPORT")
    lines.append(sep)
    lines.append(f"  Model       : {model_name}")
    lines.append(f"  Dataset     : {dataset_name}")
    lines.append(f"  Generated   : {timestamp}")
    lines.append(sep)
    lines.append("")
    lines.append(f"  {'Metric':<22} {'Train':>14} {'Test':>14} {'Δ (Test-Train)':>16}")
    lines.append("  " + "-" * 68)

    common_keys = [k for k in train_metrics if k in test_metrics and k != "N_samples"]
    for k in common_keys:
        tv = train_metrics[k]
        ev = test_metrics[k]
        if isinstance(tv, (int, float)) and isinstance(ev, (int, float)):
            delta = ev - tv
            lines.append(f"  {k:<22} {tv:>14.4f} {ev:>14.4f} {delta:>+16.4f}")
        else:
            lines.append(f"  {k:<22} {str(tv):>14} {str(ev):>14} {'—':>16}")

    lines.append("")
    lines.append(f"  Train samples: {train_metrics.get('N_samples', 'N/A')}")
    lines.append(f"  Test  samples: {test_metrics.get('N_samples', 'N/A')}")

    # Overfitting check
    train_mape = train_metrics.get("MAPE (%)", 0)
    test_mape  = test_metrics.get("MAPE (%)", 0)
    if isinstance(train_mape, (int, float)) and isinstance(test_mape, (int, float)):
        gap = test_mape - train_mape
        lines.append("")
        if gap > 10:
            lines.append("  ⚠  WARNING: Large train-test MAPE gap (>10%) -> possible OVERFITTING")
            lines.append("     Consider: more regularisation, less model complexity, or more data.")
        elif gap > 5:
            lines.append("  ⚠  NOTE: Moderate train-test gap (5-10%) — monitor for overfitting.")
        else:
            lines.append("  ✓  Train-test gap is acceptable (<5%). Model generalises well.")

    lines.append("")
    lines.append(sep)

    path = output_dir / "train_vs_test_comparison.txt"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # Also save as CSV for easy comparison
    csv_path = output_dir / "train_vs_test_comparison.csv"
    comparison = []
    for k in common_keys:
        comparison.append({
            "Metric": k,
            "Train": train_metrics[k],
            "Test": test_metrics[k],
        })
    pd.DataFrame(comparison).to_csv(csv_path, index=False)

    print(f"  Comparison (txt) -> {path}")
    print(f"  Comparison (csv) -> {csv_path}")

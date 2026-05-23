# 🔬 Investigation Report: TN XGBoost & GRNN Duplicate Issues

**Date**: 2026-05-22 | **Status**: ✅ Root causes identified, cleanup completed

---

## Issue 1: TN XGBoost-TN Testing Reports — MAPE=100%, Mean Predicted=0.0

### Root Cause: Report Generation Bug (NOT Model Bug)

The `generate_testing_report()` function in all walk-forward test scripts receives **wrong inputs**:

```diff
# Found in ALL test scripts (National + TN) for XGBoost, GRNN, ARIMA, LSTM:

  generate_testing_report(
      ...
-     y_true_test=np.array([m["rmse"] for m in all_metrics]),  # ← RMSE errors, not actual prices!
-     y_pred_test=np.zeros(len(all_metrics)),                   # ← literal zeros!
      ...
  )
```

> [!IMPORTANT]
> **This is NOT a TN-specific issue.** The same bug exists in ALL walk-forward test scripts across both National and TN. The reason National XGBoost reports appear correct is that `train_xgb.py` generates a separate testing report using the actual train/test split (80/20) with real y_true and y_pred values — this overwrites the walk-forward report.

### Evidence

| File | Line | Bug |
|------|------|-----|
| [TN/potato/XGBoost-TN/test_xgb.py](file:///f:/Project/TNAU/AI-MAKE/TN/potato/XGBoost-TN/test_xgb.py#L428-L431) | 428-431 | `y_true=RMSE values`, `y_pred=zeros` |
| [National/potato/XGBoost/test_xgb.py](file:///f:/Project/TNAU/AI-MAKE/National/potato/XGBoost/test_xgb.py#L428-L429) | 428-429 | Same bug (masked by train_xgb.py report) |
| [TN/brinjal/GRNN/test_grnn.py](file:///f:/Project/TNAU/AI-MAKE/TN/brinjal/GRNN/test_grnn.py#L398-L399) | 398-399 | Same pattern |
| [National/potato/ARIMA/test_national.py](file:///f:/Project/TNAU/AI-MAKE/National/potato/ARIMA/test_national.py#L319) | ~319 | Same pattern |

### Impact

- **Top-level testing metrics** (RMSE, MAE, MAPE, R²) are meaningless — they compare RMSE error values against zeros
- **Fold-level metrics** (in "ADDITIONAL INFORMATION" / "FOLD-LEVEL SUMMARY") are **correct** and reliable
- The TN XGBoost-TN models actually perform well:

| Commodity | Fold-Level Mean MAPE | Verdict |
|-----------|---------------------|---------|
| Potato | **7.75%** | ⭐ Excellent |
| Onion | N/A (missing report) | — |
| Tomato | ~15% (estimated) | Moderate |
| Brinjal | **15.12%** | Moderate |

### Why National XGBoost Reports Look Correct

The National `train_xgb.py` generates testing reports at training time using the real 80/20 split:

```python
# train_xgb.py lines 520-531 — generates CORRECT report
test_preds = model.predict(X_test)
test_report = generate_testing_report(
    y_true_test=y_test.values,    # ← actual prices ✅
    y_pred_test=test_preds,        # ← model predictions ✅
    ...
)
```

This report (with 385 test samples, R²=0.912) overwrites any walk-forward report generated later. The TN XGBoost-TN `train_xgb.py` does NOT generate a testing report — only a training report — so only the buggy walk-forward report exists.

---

## Issue 2: TN GRNN Training Reports Are Duplicates of National

### Root Cause: File Copy Artifact

The TN GRNN training evaluation report CSVs are **byte-for-byte identical** to their National counterparts:

```
# Proof (PowerShell Compare-Object returned no differences):
Compare-Object (National\brinjal\GRNN\output\training_evaluation_report.csv) 
               (TN\brinjal\GRNN\output\training_evaluation_report.csv) 
→ NO DIFFERENCES
```

### Evidence

| Metric | TN Brinjal GRNN (Training) | National Brinjal GRNN (Training) | Match? |
|--------|---------------------------|----------------------------------|--------|
| N_samples | 1542 | 1542 | ⚠️ TN should have ~500 |
| RMSE | 302.6704 | 302.6704 | Identical |
| MAE | 203.7757 | 203.7757 | Identical |
| MAPE | 9.2938% | 9.2938% | Identical |
| R² | 0.818223 | 0.818223 | Identical |

The TN brinjal dataset has only ~828 rows (16,608 bytes), so with 80% train split, training should be ~662 samples — NOT 1542 (which matches National's GRNN training count).

### Likely Cause

During initial project setup, National GRNN output files were bulk-copied to TN folders. The training scripts have correct code paths (`brinjal21_26.csv` for TN, `N_brinjal21_26.csv` for National), but the reports were never regenerated after the copy.

### Fix Required

Re-run TN GRNN training for all 4 vegetables to generate fresh reports with correct TN-specific metrics.

---

## Issue 3: National CSV Cleanup from TN Folders

### Completed ✅

Removed **12 National CSV files** (`N_*.csv`) from TN data directories that were left over from data copying:

| Deleted File | Size |
|-------------|------|
| `TN/brinjal/ARIMA/data/N_brinjal21_26.csv` | 54,282 B |
| `TN/brinjal/GRNN/data/N_brinjal21_26.csv` | 54,282 B |
| `TN/brinjal/lstm/data/raw/N_brinjal21_26.csv` | 54,282 B |
| `TN/brinjal/XGBoost-TN/data/N_brinjal21_26.csv` | 54,282 B |
| `TN/onion/ARIMA/data/N_onion21_26.csv` | 55,954 B |
| `TN/onion/GRNN/data/N_onion21_26.csv` | 55,954 B |
| `TN/onion/lstm/data/raw/N_onion21_26.csv` | 55,954 B |
| `TN/onion/XGBoost-TN/data/N_onion21_26.csv` | 55,954 B |
| `TN/tomato/ARIMA/data/N_tomato21_26.csv` | 54,967 B |
| `TN/tomato/GRNN/data/N_tomato21_26.csv` | 54,967 B |
| `TN/tomato/lstm/data/raw/N_tomato21_26.csv` | 54,967 B |
| `TN/tomato/XGBoost-TN/data/N_tomato21_26.csv` | 54,982 B |

> [!NOTE]
> TN potato folders did NOT have `N_` files — they used different naming (`tn_potato_prices.csv`, `potato21_26.csv`, `potato_prices.csv`).

### Remaining TN Data Files (All Correct)

All 18 remaining TN data files are properly TN-specific (16-32 KB range vs 54-56 KB for National).

---

## Updated Rankings (With Corrected TN XGBoost-TN)

Using fold-level MAPE from the walk-forward reports:

### Best Model Per Commodity (Corrected)

| Commodity | National Best | MAPE | TN Best | MAPE |
|-----------|--------------|------|---------|------|
| 🥔 Potato | **XGBoost** | 4.86% | **ARIMA** | 6.21% |
| 🧅 Onion | **GRNN** | 3.63% | **ARIMA** | 8.74% |
| 🍅 Tomato | **XGBoost** | 8.46% | **GRNN** | 20.60% |
| 🍆 Brinjal | **GRNN** | 9.29% | **ARIMA** | 14.33% |

> [!IMPORTANT]
> **TN XGBoost-TN is NOT broken** — the fold-level MAPE shows competitive performance (7.75% for potato, 15.12% for brinjal). Rankings from the initial audit need updating once the report generation bug is fixed.

### Corrected TN Potato Rankings

| Rank | Model | Fold MAPE | Status |
|------|-------|-----------|--------|
| 🥇 1 | **ARIMA** | 6.21% | ⭐ Excellent |
| 🥈 2 | **XGBoost-TN** | **7.75%** | ⭐ Excellent (was listed as broken) |
| 🥉 3 | LSTM | 14.04% | Moderate |
| 4 | GRNN | 17.72% | Moderate |

### Corrected TN Brinjal Rankings

| Rank | Model | Fold MAPE | Status |
|------|-------|-----------|--------|
| 🥇 1 | **ARIMA** | 14.33% | Moderate |
| 🥈 2 | **XGBoost-TN** | **15.12%** | Moderate (was listed as broken) |
| 🥉 3 | GRNN | 18.09% | Moderate |
| 4 | LSTM | 62.67% | Very Poor |

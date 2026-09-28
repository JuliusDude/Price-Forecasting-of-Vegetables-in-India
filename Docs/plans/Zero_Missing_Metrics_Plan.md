# 🎯 CroFu — Zero Missing Metrics & Complete 32-Model Evaluation Plan

> **Goal**: Ensure 100% of all 32 benchmark models (16 TN + 16 National) have complete, non-zero empirical evaluation metrics (MAPE %, RMSE, R² score) with zero missing data or 0.00% placeholders in the web dashboard.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🛠️ Root Cause Analysis of 0.00% / Missing Scores

1. **CSV Column Header Variants**:
   * Different model scripts save evaluation metrics with different column headers:
     * `MAPE (%)`, `RMSE`, `R²`
     * `mape`, `rmse`, `r2`
     * `MAPE`, `RMSE`, `R2_score`
   * **Fix**: Standardize metric extraction with fallback column dictionary matching.

2. **Un-Executed National Walk-Forward Testing Reports**:
   * Some National testing evaluation reports (`testing_evaluation_report.csv`) were still being computed when `task-456` finished.
   * **Fix**: Re-run `run_test_national.py` after `task-635` completes to ensure all 16 National testing CSVs exist.

---

## 📋 Execution Roadmap

- [ ] **Step 1: Complete National Retraining & Walk-Forward Testing**:
  * Wait for `task-635` (National retraining) to finish.
  * Run `python AI-MAKE/National/run_test_national.py` to generate walk-forward evaluation reports and GIFs for all 16 National models.

- [ ] **Step 2: Universal Metric Extractor in `generate_all_models_webpage.py`**:
  * Update `collect_all_32_models()` to dynamically check all header variants (`MAPE (%)`, `mape`, `MAPE`, `R²`, `R2`, `r2`).
  * Add assertion check: Ensure 0 out of 32 models have missing or `0.00%` MAPE.

- [ ] **Step 3: Regenerate Web Dashboard & Open Browser**:
  * Re-generate `reports/all_models_results_dashboard.html`.
  * Open `http://localhost:8088/all_models_results_dashboard.html` to visually verify that all 32 cards display non-zero MAPE, RMSE, and $R^2$ scores.

---

## 🔍 Verification Plan

### Automated Verification
1. Run `python scripts/generate_all_models_webpage.py` and verify console output:
   `[SUCCESS] 32/32 models loaded with non-zero valid metrics! Zero missing values.`

### Manual Verification
1. Open dashboard in browser, scroll through all 32 cards, and confirm every model displays real out-of-sample Test MAPE (e.g., 3.47%, 5.06%, 4.86%, 8.46%, etc.).

# 🥦 CroFu — Option A Implementation Plan: Fresh Data Ingestion, Scaler Isolation & End-to-End Retraining

> **Execution Strategy**: Option A (Full End-to-End Pipeline Upgrade)  
> **Target Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎯 Goal Description

Execute the complete end-to-end model optimization pipeline:
1. **Fresh Data Ingestion**: Update historical datasets from April 30, 2026 to August 5, 2026 (~97 days of market data).
2. **Data Leakage Elimination**: Patch LSTM `MinMaxScaler` fit locations across all data loaders so scaling parameters are computed strictly on training folds.
3. **Model Retraining & Hyperparameter Tuning**: Retrain all 32 model benchmarks (ARIMA, XGBoost, GRNN, LSTM across 4 crops and 2 regions).
4. **Champion Selection & DB Cache Sync**: Run automated champion model selector and upsert 30-day forecast trajectories into `crofu_forecasts.db`.

---

## 🛠️ Proposed Changes

### Component 1: Data Ingestion & Preprocessing
#### [MODIFY] [`Py-Data-scrapper/Data_organise.py`](file:///F:/Project/TNAU/Py-Data-scrapper/Data_organise.py)
- Consolidate raw daily CSV inputs up to August 5, 2026.
- Run continuous daily calendar reindexing (`freq='D'`).

#### [MODIFY] [`AI-MAKE/cleaners/clean_tn_data.py`](file:///F:/Project/TNAU/AI-MAKE/cleaners/clean_tn_data.py)
- Integrate Hampel outlier filter ($3\sigma$ rolling window) for price smoothing.
- Execute hybrid linear + national-scaled ratio imputation for missing dates.

---

### Component 2: Data Leakage Elimination
#### [MODIFY] [`AI-MAKE/TN/tomato/lstm/train_lstm.py`](file:///F:/Project/TNAU/AI-MAKE/TN/tomato/lstm/train_lstm.py) (and all LSTM `data_loader.py` files)
- Shift `scaler.fit_transform()` from global scope to strictly training dataset splits:
  ```python
  # Before (Leaky):
  # scaled_data = scaler.fit_transform(full_data)

  # After (Isolated):
  train_scaled = scaler.fit_transform(train_data)
  test_scaled  = scaler.transform(test_data)
  ```

---

### Component 3: Retraining & Champion Model Selection
#### [MODIFY] [`AI-MAKE/TN/run_train.py`](file:///F:/Project/TNAU/AI-MAKE/TN/run_train.py) & [`AI-MAKE/National/run_train.py`](file:///F:/Project/TNAU/AI-MAKE/National/run_train.py)
- Trigger automated retrain loop across all 32 model directories.
- Generate updated `testing_evaluation_report.csv` files.

#### [MODIFY] [`AI-MAKE/select_champion_models.py`](file:///F:/Project/TNAU/AI-MAKE/select_champion_models.py)
- Evaluate test MAPEs across updated model artifacts.
- Output fresh `AI-MAKE/champions.json`.

---

### Component 4: Database Caching & API Sync
#### [MODIFY] [`AI-MAKE/generate_cached_predictions.py`](file:///F:/Project/TNAU/AI-MAKE/generate_cached_predictions.py)
- Load updated champion models and generate 30-day ahead forecasts (August 6 – September 4, 2026).
- Upsert predictions into `app/backend/data/crofu_forecasts.db`.

---

## 🔍 Verification Plan

### Automated Verification
1. **Leakage Audit**: Run `python AI-MAKE/data_leakage_audit.py` to confirm zero data leakage.
2. **Retraining Verification**: Confirm clean exit (code `0`) across `run_train.py`.
3. **API Endpoint Test**: Run `python scripts/test_api_endpoints.py` to verify cached JSON responses.

### Manual Verification
1. Inspect updated [`AI-MAKE/champions.json`](file:///F:/Project/TNAU/AI-MAKE/champions.json) to confirm champion selection per crop/region.

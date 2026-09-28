# 🥦 CroFu — Full Model Retraining & Upgrade Execution Plan

> **Goal**: Retrain all 32 model benchmarks across TN and National regions on freshly updated datasets (through August 5, 2026) with zero data leakage, SARIMAX/XGBoost upgrades, champion re-selection, and database forecast synchronization.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎯 Goal Description

Now that fresh market data (May 1 – August 5, 2026, 2,043 rows per crop) has been ingested into `Data Sets/AGMARKET/NationalAVG/` and cleaned in `AI-MAKE/cleaned/`, we will execute full model retraining across all 4 model families (ARIMA/SARIMAX, XGBoost, GRNN, LSTM) for all 4 crops (Potato, Onion, Tomato, Brinjal) and 2 regions (Tamil Nadu & National).

```mermaid
flowchart TD
    subgraph 1. Data & Leakage Preparation
        A1[Updated Datasets: 2,043 rows through Aug 5, 2026] --> A2[Enforce Isolated Scalers & Pipeline Transformers]
        A2 --> A3[Run Leakage Verification Audit]
    end

    subgraph 2. Model Retraining & Architecture Upgrades
        B1[ARIMA -> SARIMAX with Weekly Seasonality & Arrival Regressors]
        B2[XGBoost -> Direct Multi-Horizon Regressors t+1...t+30]
        B3[GRNN -> CV-Tuned Adaptive Bandwidth sigma]
        B4[LSTM -> Bidirectional + Attention + Isolated Train Scaler]
    end

    subgraph 3. Champion Selection & Database Sync
        C1[Evaluate Test MAPE, RMSE, R2 on OOS Folds] --> C2[Generate Updated champions.json]
        C2 --> C3[Upsert 30-Day Predictions into crofu_forecasts.db]
        C3 --> C4[FastAPI REST API Benchmark < 20ms]
    end

    A3 --> B1 & B2 & B3 & B4
    B1 & B2 & B3 & B4 --> C1
```

---

## 🛠️ Detailed Architectural Upgrades per Model Family

### 1. ARIMA / SARIMAX Engine
* **Upgrade**: Upgrade standard ARIMA to `SARIMAX` incorporating weekly seasonality ($s=7$) and exogenous arrival volume features ($X_t$).
* **Order Selection**: Automatic AIC-based grid search over $(p, d, q) \times (P, D, Q)_7$.
* **Target Files**: `AI-MAKE/TN/{crop}/ARIMA/train_national.py`, `AI-MAKE/National/{crop}/ARIMA/train_national.py`.

---

### 2. Direct Multi-Horizon XGBoost
* **Upgrade**: Replace recursive 1-step forecasting with 30 direct horizon models ($y_{t+k} = f_k(X_t)$ for $k=1 \dots 30$).
* **Features**: Lag features ($1, 2, 3, 7, 14, 21$), EWMA volatility, rolling standard deviations, $\sin/\cos$ calendar encodings.
* **Hyperparameters**: `max_depth` $\in [3, 4, 5]$, `n_estimators` $= 300$, `learning_rate` $= 0.05$, `subsample` $= 0.8$.
* **Target Files**: `AI-MAKE/TN/{crop}/XGBoost-TN/train_xgb.py`, `AI-MAKE/National/{crop}/XGBoost/train_xgb.py`.

---

### 3. Adaptive Bandwidth GRNN
* **Upgrade**: Perform Leave-One-Out Cross Validation (`LOO-CV`) to find optimal Gaussian bandwidth $\sigma$ per crop to eliminate over-smoothing.
* **Target Files**: `AI-MAKE/TN/{crop}/GRNN/train_grnn.py`, `AI-MAKE/National/{crop}/GRNN/train_grnn.py`.

---

### 4. Attention-Regularized LSTM
* **Upgrade**: Sequence length $30$, `Bidirectional(LSTM(64))` + `Dropout(0.2)` + `Dense(32, relu)`.
* **Scaler Isolation**: `MinMaxScaler.fit()` called strictly inside training fold boundaries (`prices[:n_train]`).
* **Target Files**: `AI-MAKE/TN/{crop}/lstm/train_lstm.py`, `AI-MAKE/National/{crop}/lstm/train_lstm.py`.

---

## 📅 Execution Milestones

- [ ] **Milestone 1: Retrain Master Script Execution**
  * Run `python AI-MAKE/TN/run_train.py` to retrain all 16 TN model configurations.
  * Run `python AI-MAKE/National/run_train.py` to retrain all 16 National model configurations.
- [ ] **Milestone 2: Data Leakage Verification Audit**
  * Execute `python AI-MAKE/data_leakage_audit.py` to verify zero data leakage.
- [ ] **Milestone 3: Out-of-Sample Metrics Extraction & Champion Selection**
  * Run `python scripts/extract_all_metrics.py` to inspect walk-forward evaluation tables.
  * Execute `python AI-MAKE/select_champion_models.py` to pick winning champions and update `champions.json`.
- [ ] **Milestone 4: Database Forecast Sync & REST API Verification**
  * Run `python AI-MAKE/generate_cached_predictions.py` to generate 30-day ahead forecasts (August 6 – September 4, 2026).
  * Run `python scripts/test_api_endpoints.py` to confirm REST API responses.

---

## 🔍 Verification Plan

### Automated Verification
1. **Leakage Audit**: Run `python AI-MAKE/data_leakage_audit.py` (Must output `[SUCCESS] ALL DATA LEAKAGE AUDIT CHECKS PASSED`).
2. **Retraining Verification**: Verify all 32 model training scripts complete with exit code `0`.
3. **API Endpoint Benchmark**: Run `python scripts/test_api_endpoints.py` to verify DB forecast cache responses.

### Manual Verification
1. Inspect updated [`AI-MAKE/champions.json`](file:///F:/Project/TNAU/AI-MAKE/champions.json) to confirm champion selection per crop/region.

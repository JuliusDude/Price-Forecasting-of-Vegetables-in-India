# 🥦 CroFu — Existing Models Retraining & Hyperparameter Tuning Plan

> **Scope Restriction**: Work exclusively on the existing 4 model architectures (ARIMA, XGBoost, GRNN, LSTM). No new model types will be added.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎯 Goal Description

Optimize and hyperparameter-tune the existing **4 core time-series architectures** across all 32 benchmark configurations (4 Vegetables $\times$ 4 Models $\times$ 2 Regions) using our updated August 5, 2026 daily market datasets ($2,043$ rows per crop).

```mermaid
flowchart TD
    subgraph Existing 4 Models Suite
        M1[ARIMA: (p,d,q) Order Grid Search]
        M2[XGBoost: depth, learning_rate, n_estimators, reg_alpha, reg_lambda]
        M3[GRNN: LOO-CV Gaussian Bandwidth sigma Tuning]
        M4[LSTM: Sequence Window, Learning Rate, Dropout 0.2]
    end

    subgraph Subagent Orchestration
        M1 & M2 & M3 & M4 --> S1[Subagent 1: TN Models Retraining]
        M1 & M2 & M3 & M4 --> S2[Subagent 2: National Models Retraining]
    end

    S1 & S2 --> C1[Data Leakage Audit Verification]
    C1 --> C2[Select Updated Champion Models in champions.json]
    C2 --> C3[Upsert Predictions into crofu_forecasts.db Cache]
```

---

## 🛠️ Hyperparameter Search Space for Existing Models

1. **ARIMA**:
   * Grid search over non-seasonal orders: $p \in [0, 1, 2, 3, 4, 5]$, $d \in [1, 2]$, $q \in [0, 1, 2, 3, 4, 5]$.
   * Evaluated via minimum AIC and out-of-sample walk-forward RMSE.

2. **XGBoost**:
   * `max_depth`: `[3, 4, 5, 6]`
   * `n_estimators`: `[100, 200, 300, 500]`
   * `learning_rate`: `[0.01, 0.03, 0.05, 0.1]`
   * `subsample`: `[0.7, 0.8, 0.9]`, `colsample_bytree`: `[0.7, 0.8, 0.9]`
   * Regularization: `reg_alpha`: `[0.0, 0.1, 1.0]`, `reg_lambda`: `[0.5, 1.0, 2.0]`

3. **GRNN (General Regression Neural Network)**:
   * `sigma` (smoothing bandwidth): Grid search via Leave-One-Out CV across log-space range $\sigma \in [0.01 \times \text{std}, 2.0 \times \text{std}]$.

4. **LSTM (Long Short-Term Memory Network)**:
   * Lookback Sequence Length: `[14, 30, 45, 60]`
   * Layer Units: `[32, 64, 128]`
   * Dropout Rate: `[0.1, 0.2, 0.3]`
   * Batch Size: `[16, 32, 64]`, Epochs: `50` (with EarlyStopping patience=10)
   * Scaler Isolation: Fit `MinMaxScaler` strictly on `prices[:n_train]`.

---

## 📅 Subagent Execution Roadmap

- [ ] **Subagent 1: TN Models Manager**
  * Execute hyperparameter search and retraining for all 16 TN model configurations in `AI-MAKE/TN/`.
- [ ] **Subagent 2: National Models Manager**
  * Execute hyperparameter search and retraining for all 16 National model configurations in `AI-MAKE/National/`.
- [ ] **Master Orchestrator (Parent Agent)**
  * Run `data_leakage_audit.py` to confirm zero data leakage.
  * Run `select_champion_models.py` to produce updated `champions.json`.
  * Sync database predictions via `generate_cached_predictions.py`.

---

## 🔍 Verification Plan

### Automated Verification
1. **Leakage Audit**: Run `python AI-MAKE/data_leakage_audit.py` to verify zero data leakage.
2. **Evaluation Metrics**: Run `python scripts/extract_all_metrics.py` to verify out-of-sample MAPE reduction across tuned models.
3. **DB Forecast Sync**: Run `python scripts/test_api_endpoints.py` to verify REST API cached forecast delivery.

### Manual Verification
1. Compare before/after out-of-sample test MAPEs in `AI-MAKE/champions.json`.

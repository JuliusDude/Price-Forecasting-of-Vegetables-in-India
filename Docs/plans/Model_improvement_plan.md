# 🥦 CroFu — Master Model Improvement Plan: Deep Analysis, Verification & Architectural Enhancements

> **Document Version**: 2.0  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎯 Executive Summary & Objectives

The goal of this plan is to execute a rigorous **two-step optimization framework** to elevate the price forecasting accuracy, robustness, and generalizability of the **CroFu** vegetable market time-series models across Tamil Nadu (TN) and National Mandis.

```mermaid
flowchart TD
    subgraph Step 1: Deep Analysis & Verification
        A1[Dataset Audit: Jan 2021 – Apr 30, 2026] --> A2[Analyze 32 Model Benchmarks]
        A2 --> A3[Bias / Variance & Data Leakage Verification]
        A3 --> A4[Identify Horizon Error Degradation t+1 to t+30]
    end

    subgraph Step 2: Model & Preprocessing Upgrades
        B1[Data Ingestion: May 1 – Aug 5, 2026 Fresh Data] --> B2[Advanced Preprocessing & Outlier Filtering]
        B2 --> B3[Feature Engineering: Cross-Mandi Lags & EWMA]
        B3 --> B4[Architecture Upgrades: SARIMAX, XGBoost Direct, LSTM-Attention]
        B4 --> B5[Ensemble Meta-Learner Blending]
    end

    A4 --> B1
    B5 --> C[(Database Caching & Production REST API)]
```

---

## 🔍 STEP 1: Deep Model & Dataset Analysis & Verification

### 1.1 Dataset Diagnostics & Coverage Audit

| Dataset | Region | Date Range | Total Records | Missing Gaps | Primary Challenge |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`N_potatoes21_26.csv`** | National | Jan 1, 2021 – Apr 30, 2026 | 1,946 rows | Minor weekend gaps | Long series; high seasonal variance |
| **`N_onion21_26.csv`** | National | Jan 1, 2021 – Apr 30, 2026 | 1,946 rows | Minor weekend gaps | Extreme price spikes (export policy shifts) |
| **`N_tomato21_26.csv`** | National | Jan 1, 2021 – Apr 30, 2026 | 1,946 rows | Minor weekend gaps | High volatility & monsoon supply shocks |
| **`N_brinjal21_26.csv`** | National | Jan 1, 2021 – Apr 30, 2026 | 1,946 rows | Minor weekend gaps | Moderate noise; local demand swings |
| **`potato21_26.csv`** | TN Regional | Jul 8, 2024 – Apr 30, 2026 | 643 rows | Mandi closing days | **Short dataset (~1.8 yrs)** $\rightarrow$ High Variance risk |
| **`onion21_26.csv`** | TN Regional | Aug 17, 2023 – Apr 30, 2026 | 672 rows | Mandi closing days | High skewness & long-tail price spikes |
| **`tomato21_26.csv`** | TN Regional | Oct 31, 2023 – Apr 30, 2026 | 650 rows | Mandi closing days | Extreme volatility; seasonal collapse |
| **`brinjal21_26.csv`** | TN Regional | Jul 8, 2024 – Apr 30, 2026 | 643 rows | Mandi closing days | High local variance; missing covariates |

> [!WARNING]
> **Data Gap Identified**: All existing datasets end on **April 30, 2026**. Because today is **August 5, 2026**, there are **97 days (~3.2 months) of missing market data** (May 1 to Aug 5, 2026). Retraining on stale April 2026 data causes severe forecast drift during current summer/monsoon price regimes.

---

### 1.2 Benchmark Results & Bias/Variance Diagnostics

Across the 32 model evaluation configurations (4 Vegetables $\times$ 4 Models $\times$ 2 Regions), the evaluation yields the following performance profile:

```
                      CURRENT MODEL PERFORMANCE PROFILE
  ─────────────────────────────────────────────────────────────────────────────
  Model       Win Rate   Avg Test MAPE   Bias Status       Variance Status
  ─────────────────────────────────────────────────────────────────────────────
  ARIMA       87.5% (7/8) 5.6% - 15.8%   Moderate Bias     Very Low Variance
  XGBoost     12.5% (1/8) 8.4% - 18.2%   Low Bias          High Variance (TN)
  GRNN         0.0% (0/8) 14.1% - 24.5%  High Bias         Flat Smoothing
  LSTM         0.0% (0/8) 16.5% - 28.1%  High Instability  Overfitting on TN
  ─────────────────────────────────────────────────────────────────────────────
```

#### Detailed Model Breakdown:

1. **ARIMA (Auto-Regressive Integrated Moving Average)**
   * **Strengths**: Robust baseline; wins 7 of 8 benchmarks (TN Potato: 5.63% MAPE, TN Onion: 7.20% MAPE, National Potato: 7.42% MAPE).
   * **Weaknesses / Bias Issue**: High structural bias on non-stationary, highly volatile crops like Tomato ($\text{MAPE} > 22.89\%$, $R^2 = 0.178$). Cannot incorporate exogenous features like arrival volumes or climate indicators.

2. **XGBoost (Gradient Boosted Trees)**
   * **Strengths**: Captures non-linear feature interactions; won National Tomato ($\text{MAPE} = 8.46\%$, $R^2 = 0.901$).
   * **Weaknesses / Variance Issue**: High variance on small TN regional datasets ($N \approx 640$). Recursive multi-step forecasting causes error accumulation from day 1 to day 30.

3. **GRNN (General Regression Neural Network)**
   * **Strengths**: Fast non-parametric kernel regression.
   * **Weaknesses / Bias Issue**: Fixed global smoothing parameter $\sigma$ causes severe over-smoothing, flattening 30-day forecast curves toward global historical means.

4. **LSTM (Long Short-Term Memory Network)**
   * **Strengths**: Captures long-range temporal dependencies.
   * **Weaknesses / Overfitting Issue**: Severely overfits on small TN datasets ($N < 700$ rows) without adequate regularization, resulting in high out-of-sample variance ($\text{MAPE} > 26\%$).

---

## 🛠️ STEP 2: Comprehensive Improvement & Preprocessing Engine

### 2.1 Ingestion of Fresh Data (May 1 – August 5, 2026)

To eliminate market regime drift, we will execute automated scrapers to ingest the 97 missing days:

1. **Scraper Execution**: Run `Py-Data-scrapper/Data_organise.py` to pull daily mandi prices and arrival quantities from Agmarknet.
2. **Calendar Reindexing**: Apply continuous daily calendar index (`freq='D'`) with forward-fill (`ffill()`) for Sunday/holiday closures.
3. **Outlier Filtering**: Apply a Hampel filter ($3\sigma$ rolling window) to remove erroneous keying spikes while preserving valid economic price shocks.

```python
# Proposed Hampel Outlier Filter
def remove_price_anomalies(df: pd.DataFrame, window: int = 7, n_sigmas: int = 3) -> pd.DataFrame:
    rolling_median = df['price'].rolling(window=window, min_periods=1).median()
    rolling_std = df['price'].rolling(window=window, min_periods=1).std().fillna(0)
    difference = (df['price'] - rolling_median).abs()
    outlier_idx = difference > (n_sigmas * rolling_std)
    df.loc[outlier_idx, 'price'] = np.nan
    df['price'] = df['price'].interpolate(method='time').ffill().bfill()
    return df
```

---

### 2.2 Feature Engineering & Scaler Isolation

To combat bias and variance, we will introduce rich domain-specific feature vectors while strictly preserving zero data leakage:

```mermaid
flowchart LR
    A[Raw Daily Prices & Arrivals] --> B[Temporal Encodings: sin/cos Day/Month]
    A --> C[Cross-Region Lags: National Price -> TN Demand]
    A --> D[Rolling Volatility: 7d, 14d, 30d std & EWMA]
    B & C & D --> E[Strict Time-Series Pipeline Scaler]
    E --> F[Training Folds Only]
```

1. **Cross-Mandi Lags**: Inject National market average price as an exogenous feature into TN regional models (e.g. Nashik onion prices leading TN retail prices by 3–5 days).
2. **Rolling EWMA & Volatility**: Add Exponential Weighted Moving Averages ($\alpha=0.1, 0.3$) and 7d/14d rolling standard deviation to signal regime shifts to tree & neural models.
3. **Cyclical Date Features**: Encode Day of Week ($0-6$) and Month of Year ($1-12$) using $\sin/\cos$ transformations:
   $$\text{month\_sin} = \sin\left(\frac{2\pi \times \text{month}}{12}\right), \quad \text{month\_cos} = \cos\left(\frac{2\pi \times \text{month}}{12}\right)$$

---

### 2.3 Model Architecture & Training Upgrades

```
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                 UPGRADED MODEL ARCHITECTURE SUITE                       │
  ├──────────────┬──────────────────────────────────────────────────────────┤
  │ Model        │ Proposed Architectural Upgrade                           │
  ├──────────────┼──────────────────────────────────────────────────────────┤
  │ SARIMAX      │ Add seasonal terms (P,D,Q)s + arrival volume regressors   │
  │ XGBoost      │ Direct Multi-Horizon Regressors (30 models t+1...t+30)    │
  │ GRNN         │ Adaptive Bandwidth (CV-tuned sigma per commodity)        │
  │ LSTM         │ Bidirectional + Multi-Head Attention + Dropout (0.2)      │
  │ Ensemble     │ Stacking Meta-Learner (Inverse-Variance Weighted Blend)   │
  └──────────────┴──────────────────────────────────────────────────────────┘
```

#### Detailed Architecture Enhancements:

1. **SARIMAX with Exogenous Regressors**:
   - Replace standard ARIMA with `statsmodels.tsa.statespace.sarimax.SARIMAX`.
   - Incorporate weekly seasonality ($s=7$) and exogenous arrival volumes ($X_t$) to solve high Tomato bias.

2. **Direct Multi-Horizon XGBoost**:
   - Replace recursive single-step forecasting with 30 direct horizon models ($y_{t+k} = f_k(X_t)$ for $k=1 \dots 30$).
   - Eliminates recursive compounding of prediction errors.

3. **Attention-Enhanced LSTM**:
   - Introduce a 30-day lookback sequence window with `Bidirectional(LSTM(64))` + `AdditiveAttention` + `Dropout(0.2)`.
   - Regularize using Weight Decay ($10^{-4}$) and Cosine Annealing learning rate schedule to prevent TN dataset overfitting.

4. **Ensemble Stacking Meta-Model**:
   - Blend predictions across SARIMAX, XGBoost, and LSTM:
     $$\hat{y}_{t+k} = w_1 \hat{y}_{\text{SARIMAX}} + w_2 \hat{y}_{\text{XGBoost}} + w_3 \hat{y}_{\text{LSTM}}$$
   - Weights $w_i$ are assigned inversely proportional to each model's out-of-sample validation variance ($\frac{1}{\sigma_i^2}$).

---

## 📅 Implementation Milestones

- [ ] **Milestone 1: Data Scrape & Ingestion (May 1 – Aug 5, 2026)**
  * Scrape latest Agmarknet daily price data.
  * Execute Hampel outlier filtering and continuous calendar reindexing.
- [ ] **Milestone 2: Preprocessing & Feature Pipeline Upgrade**
  * Build cross-region lag features and cyclical temporal encodings.
  * Enforce strict `scikit-learn` Pipeline isolation on training splits.
- [ ] **Milestone 3: Model Retraining & Architecture Overhaul**
  * Implement SARIMAX with exogenous variables.
  * Implement Direct Multi-Horizon XGBoost ($t+1 \dots t+30$).
  * Build Attention-Regularized Bidirectional LSTM.
- [ ] **Milestone 4: Bias/Variance Evaluation & Ensemble Blending**
  * Run 5-fold expanding-window walk-forward validation.
  * Compute horizon-specific metrics ($t+1, t+7, t+14, t+30$).
  * Construct inverse-variance weighted ensemble meta-model.
- [ ] **Milestone 5: Champion Selection & Database Sync**
  * Execute `AI-MAKE/select_champion_models.py` and output updated `champions.json`.
  * Sync 30-day forecast trajectories into `crofu_forecasts.db`.

---

## 🔍 Verification & Diagnostic Plan

### Automated Tests
1. **Data Leakage Test**: Run `python AI-MAKE/data_leakage_audit.py` to confirm zero temporal overlap and valid scalers.
2. **Metrics Audit**: Run `python scripts/extract_all_metrics.py` to verify out-of-sample MAPE reduction ($\text{Target MAPE} < 10\%$ across all crops).
3. **FastAPI Benchmark**: Test `/api/v1/forecast/{region}/{commodity}` endpoint to ensure response time remains $< 20\text{ms}$.

### Manual Verification
1. Inspect learning curves (Train Loss vs Val Loss) for LSTM to confirm zero overfitting.
2. Verify 30-day forecast curves in Landing Page / App UI to ensure smooth, realistic trajectories without flatline artifacts.

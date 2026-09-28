# 🔬 CroFu — Zero-Bias AI Engineering Model Audit Plan

> **Goal**: Perform an unbiased, rigorous AI engineering audit of all 32 time-series model pipelines (ARIMA, XGBoost, GRNN, LSTM across TN and National regions). Deeply audit data leakage risks, lookahead bias, ratio scaling data imputation ratios, feature engineering, scaler scope, and model generalization.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🔍 Audit Scope & Inspection Pillars

```mermaid
flowchart TD
    subgraph 1. Data Imputation & Ratio Scaling Audit
        I1[Verify Ratio Scaling R = Mean TN / Mean Nat]
        I2[Check Imputation Temporal Leakage]
        I3[Verify Outlier Flagging Rules]
    end

    subgraph 2. Feature Engineering & Lag Leakage Audit
        F1[Check Lag Feature Shift Directives: shift +1 vs -1]
        F2[Verify Target Variable Exclusion in X_train]
        F3[Check Rolling Windows & Moving Averages]
    end

    subgraph 3. Scaler & Normalization Scope Audit
        S1[Inspect MinMaxScaler.fit Isolation]
        S2[Verify Scaler Fit on Train Split Only]
        S3[Check Inverse Transform Accuracy]
    end

    subgraph 4. Walk-Forward Evaluation & Generalization
        W1[Inspect Walk-Forward Fold Split Boundaries]
        W2[Check Train vs Test MAPE & Overfitting Gaps]
        W3[Verify Hyperparameter Cross-Validation Isolation]
    end

    I1 & I2 & I3 & F1 & F2 & F3 & S1 & S2 & S3 & W1 & W2 & W3 --> A[Comprehensive AI Audit Report]
```

---

## 📋 Specific AI Engineering Audit Checklist

### 1. Data Imputation & Ratio Scaling Audit (`clean_tn_data.py`)
- **Ratio Calculation**: Verify whether $R = \frac{\mu_{\text{TN}}}{\mu_{\text{National}}}$ is calculated over strictly overlapping dates or all dates.
- **Boundary Leakage**: Ensure National ratio scaling does not use future National prices to impute past missing TN prices.

### 2. Temporal Data Leakage & Feature Engineering Audit
- **Shift Directions**: Inspect all `shift()` calls in feature engineering scripts (`xgb_utils.py`, `data_loader.py`, `grnn_utils.py`). Verify that all lag shifts use positive integers (`+1, +2, ..., +14`) and zero negative shifts (`-1`).
- **Data Loaders**: Check `MinMaxScaler.fit()` in all 8 LSTM `data_loader.py` files to confirm scaling parameters are computed strictly on `train_data` before sequence creation.

### 3. Hyperparameter Search & Walk-Forward Isolation
- **Search Scope**: Inspect ARIMA order search (`p,d,q`), XGBoost grid search (`max_depth, learning_rate, n_estimators`), GRNN LOO-CV bandwidth `sigma`, and LSTM sequence lookback windows.
- **Validation Fold Isolation**: Verify that out-of-sample test folds (last 20% of data) are never seen during hyperparameter grid search or cross-validation.

### 4. Overfitting / Bias-Variance Risk Analysis
- **Train vs Test MAPE Gap**: Flag any model where Train MAPE is $< 1\%$ but Test MAPE is $> 10\%$ (overfitting signal).
- **Underfitting Signal**: Flag any model where Test $R^2 < 0.30$ or MAPE $> 20\%$.

---

## 📅 Proposed Execution Roadmap

- [ ] **Step 1: Automated AI Audit Runner Script**:
  * Build `scripts/run_unbiased_model_audit.py` to programmatically inspect all python files, data loaders, imputation ratios, lag shifts, and evaluation reports across `AI-MAKE/TN/` and `AI-MAKE/National/`.

- [ ] **Step 2: Generate Comprehensive Audit Report**:
  * Output detailed audit findings to `reports/comprehensive_ai_engineering_model_audit.md`.

- [ ] **Step 3: Remediation & Verification**:
  * If any leakage, ratio mismatch, or feature anomaly is detected, patch the code and re-verify.

---

## 🔍 Verification Plan

### Automated Verification
1. Run `python scripts/run_unbiased_model_audit.py`.
2. Inspect generated markdown audit report at `F:\Project\TNAU\reports\comprehensive_ai_engineering_model_audit.md`.

### Manual Verification
1. Review ratio scaling formula, lag shift directions, and scaler fit scopes line-by-line in audit output.

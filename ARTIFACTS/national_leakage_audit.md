# 🔒 Data Leakage Audit — National Average Models

**Scope**: All 16 model–commodity combinations in `AI-MAKE/National/` (LSTM, ARIMA, GRNN, XGBoost × Potato, Onion, Tomato, Brinjal).  
**Data period**: AGMARKET 2021-01-01 → 2026-04-30 (1,946 observations per commodity).  
**Auditor**: Automated code review  
**Date**: 2026-05-21

---

## Executive Summary

| Severity | Count | Status |
| :--- | :---: | :--- |
| 🔴 **CRITICAL** (inflates reported metrics) | **1** | Affects all 4 LSTM models |
| 🟠 **HIGH** (methodological risk) | **2** | Affects GRNN (all 4) and XGBoost momentum |
| 🟡 **MEDIUM** (best-practice violations) | **3** | ARIMA refit, GRNN sigma locking, LSTM callback |
| 🟢 **CLEAN** | — | ARIMA walk-forward, XGBoost walk-forward structure |

> [!CAUTION]
> **The single most damaging finding is LSTM-L1 (scaler leakage)**. The MinMaxScaler is `fit_transform`'ed on the **entire** dataset (train + test) before the train/test split. This means the LSTM's reported MAPEs (3.92%–10.76%) are **optimistically biased** and cannot be directly compared to the walk-forward validated ARIMA/GRNN/XGBoost metrics.

---

## 🔴 CRITICAL — Metrics Are Inflated

### LSTM-L1: MinMaxScaler Fitted on Entire Dataset (All 4 Commodities)

**Affected files** (identical pattern in all four commodities):
- [`potato/lstm/utils/data_loader.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/lstm/utils/data_loader.py#L12-L26)
- [`onion/lstm/utils/data_loader.py`](file:///f:/Project/TNAU/AI-MAKE/National/onion/lstm/utils/data_loader.py#L12-L26)
- [`tomato/lstm/utils/data_loader.py`](file:///f:/Project/TNAU/AI-MAKE/National/tomato/lstm/utils/data_loader.py#L12-L26)
- [`brinjal/lstm/utils/data_loader.py`](file:///f:/Project/TNAU/AI-MAKE/National/brinjal/lstm/utils/data_loader.py#L12-L26)

**The bug** (lines 18–21 in each file):
```python
prices = df["price"].values.reshape(-1, 1)

scaler = MinMaxScaler()
scaled = scaler.fit_transform(prices)    # ← ENTIRE dataset, before split!
```

Then in [`train_lstm.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/lstm/train_lstm.py#L94-L102):
```python
scaled_data, df = load_series()   # scaler already fitted on ALL data
X, y = create_sequences(scaled_data, SEQ_LENGTH)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, shuffle=False)
```

**Why this is leakage**: `MinMaxScaler().fit_transform(prices)` computes `min` and `max` across *all 1,946 days*, including the ~575 test-set days. Every training sample now encodes knowledge of the future price range (the global min/max). The network learns features that are partially conditioned on the test distribution.

**Impact assessment**:
- For a steadily trending or bounded series (Potato), the effect is moderate — the min/max wouldn't change much even if test data were excluded.
- For a **highly volatile** series (Tomato, Onion) where extreme spikes cluster near the end of the series, the effect can be significant. The scaler "knows" about future extremes.
- This leakage **does not exist** in ARIMA, GRNN, or XGBoost because they operate on raw prices without scaling.

**Fix**:
```diff
-    scaler = MinMaxScaler()
-    scaled = scaler.fit_transform(prices)
+    # Fit scaler only on training portion (first 70%)
+    n_train = int(len(prices) * 0.7)
+    scaler = MinMaxScaler()
+    scaler.fit(prices[:n_train])
+    scaled = scaler.transform(prices)
```
Or better yet, accept the `train_size` as a parameter so train/test boundaries are controlled from a single place.

---

## 🟠 HIGH — Methodological Risks

### GRNN-H1: Normalisation on Full Training Slice Includes Future in Walk-Forward Context

**Affected files** (all 4 commodities — same `grnn_model.py`):
- [`potato/GRNN/grnn_model.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/GRNN/grnn_model.py#L141-L148)

**The issue** (lines 143–148):
```python
self._price_min = series.min()
self._price_max = series.max()
series_norm = (series - self._price_min) / (self._price_max - self._price_min + 1e-8)
X, y = self._make_windows(series_norm, self.lag)
```

During walk-forward validation ([`test_grnn.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/GRNN/test_grnn.py#L206-L207)):
```python
g = GRNN(sigma=used_sigma, lag=lag)
g.fit(train.values, verbose=False)   # train = series[:train_end_idx]
```

At first glance this looks clean — `g.fit()` receives only the training slice, so `_price_min/_price_max` are derived from training data only. **This is actually correct during walk-forward.**

However, during the **training phase** ([`train_grnn.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/GRNN/train_grnn.py#L284-L286)):
```python
grnn_full = GRNN(sigma=sigma, lag=LAG)
grnn_full.fit(series.values, verbose=False)   # ← FULL series including test
```

The final saved model is fitted on the **entire dataset** (train + test). This is intentional for deployment (maximise data), but the `sigma` used was optimised on just the training portion. This creates a **subtle mismatch**: the LOO-CV that found σ was done on training data in one scale, but the saved model normalises on a different scale (full data). The sigma may be sub-optimal for the full data's scale.

**Severity**: Medium-High. Does not affect the reported walk-forward metrics (those are clean), but the saved model used for future forecasting may have a slightly mis-calibrated sigma.

---

### XGB-H2: Momentum Features Use Future Prices (`pct_change` Without Shift)

**Affected file**: [`potato/XGBoost-TN/xgb_utils.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/XGBoost-TN/xgb_utils.py#L166-L167) (same code in all 4 commodities)

```python
feat["momentum_7"]  = feat["price"].pct_change(7)   * 100
feat["momentum_14"] = feat["price"].pct_change(14)  * 100
```

**The issue**: `pct_change(7)` computes `(price[t] - price[t-7]) / price[t-7]`. This uses `price[t]` — the **current day's price, which is the target variable**. For row `t`, the feature `momentum_7` encodes `price[t]` itself.

Compare to the lag and rolling features, which correctly use `.shift(1)`:
```python
feat[f"roll_mean_{w}"] = feat["price"].shift(1).rolling(w).mean()   # ✓ shifted
feat[f"roll_std_{w}"]  = feat["price"].shift(1).rolling(w).std()    # ✓ shifted
```

**Impact**: This is **target leakage**. The model has a feature that is a direct mathematical transformation of the target variable. In theory, XGBoost could learn to reverse-engineer the current price from `momentum_7 * price[t-7] / 100 + price[t-7]`. In practice, the degree of leakage depends on how much the tree splits actually exploit this feature.

Looking at the feature importances from the Potato model output:
```
roll_mean_3             3572618.5
lag_2                   3448125.2
roll_mean_7             2165541.0
lag_5                   864537.0
lag_1                   452791.8
```
`momentum_7` ranks 8th (12,911.5 gain) and `momentum_14` ranks 9th (10,692.1 gain) — relatively low importance. But for Tomato:
```
momentum_14             351535.9
momentum_7              349837.8
```
These rank **6th and 7th** — more significant leakage.

**Fix**:
```diff
-    feat["momentum_7"]  = feat["price"].pct_change(7)   * 100
-    feat["momentum_14"] = feat["price"].pct_change(14)  * 100
+    feat["momentum_7"]  = feat["price"].shift(1).pct_change(7)   * 100
+    feat["momentum_14"] = feat["price"].shift(1).pct_change(14)  * 100
```

---

## 🟡 MEDIUM — Best-Practice Violations

### ARIMA-M1: Best Model Refitted on Full Series Before Saving

**Affected file**: [`potato/ARIMA/train_national.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/ARIMA/train_national.py#L199-L213) (all 4 commodities)

```python
# Lines 199-213: After finding best order on train set...
for cand in sorted_r:
    fr = fit_arima(series, cand["order"])   # ← refits on FULL series
    ...
    final_fit = fr
```

The best ARIMA order is selected using the training set (80/20 split, line 146–147), which is correct. However, the **saved model** is then refitted on the full series (train + test). This means the saved model's coefficients have "seen" test data.

**Impact on reported metrics**: **None**. The walk-forward metrics in `test_national.py` refit ARIMA on each expanding window independently — they do not use the saved model. The reported walk-forward MAPEs are clean.

**Impact on deployment**: The deployed model has slightly better coefficients (more data), which is actually the correct thing to do for forecasting. This is **standard practice** — not a bug.

**Verdict**: ✅ Clean for reported metrics. Acceptable for deployment.

---

### GRNN-M2: Sigma Locked After First Fold in Walk-Forward

**Affected file**: [`potato/GRNN/test_grnn.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/GRNN/test_grnn.py#L208-L210) (all 4 commodities)

```python
g = GRNN(sigma=used_sigma, lag=lag)
g.fit(train.values, verbose=False)
if used_sigma is None:
    used_sigma = g._sigma_   # ← lock sigma from fold 1 onwards
```

After the first fold, `used_sigma` is fixed and re-used for all subsequent folds without re-optimisation. This is a **performance optimisation** (LOO-CV is O(n²) per fold), but it means later folds use a sigma tuned on 90 days of data, even when they have 1,800+ days.

**Impact**: The sigma found on 90 days is likely suboptimal for later folds with more data. This could slightly **inflate** GRNN errors (making GRNN look worse than it really is). It does not introduce leakage — it introduces a **conservative bias**.

**Verdict**: Not leakage, but a methodological weakness that may penalise GRNN.

---

### LSTM-M3: Test Data Fed to Training Callback (Visualisation Leakage)

**Affected file**: [`potato/lstm/train_lstm.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/lstm/train_lstm.py#L112-L114) (all 4 commodities)

```python
gif_callback = TrainingPlotCallback(X_test, y_test_inv_cb, scaler, OUTPUT_DIR)
```

The `TrainingPlotCallback` receives the **full test set** and runs `model.predict(self.X_test)` at the end of every epoch. While `X_test` is only used for **visualisation** (generating GIF frames), it is passed to `model.predict()` during training, which means:

1. The test data flows through the model's forward pass during training.
2. In TensorFlow/Keras, `.predict()` does not update weights, so there is **no gradient-based leakage**.
3. However, if eager execution is on, TF may cache batch norm statistics or similar state. For this model (LSTM + Dense, no BatchNorm), this is a non-issue.

**Verdict**: No actual leakage for this architecture, but it is bad practice. The callback should use a separate validation split, not the test set.

---

## 🟢 CLEAN — Models With No Leakage

### ARIMA Walk-Forward Validation ✅

The [`test_national.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/ARIMA/test_national.py#L140-L189) walk-forward loop is **correctly implemented**:

```python
for fold, end_idx in enumerate(fold_starts, 1):
    train  = series.iloc[:end_idx]         # ✓ only past data
    actual = series.iloc[end_idx: end_idx + horizon]
    res = ARIMA(train, order=order, ...).fit()   # ✓ refit on train only
    fc  = res.get_forecast(steps=len(actual))    # ✓ pure forecast
```

- Training window expands chronologically ✓
- No future data leaks into training ✓
- ARIMA is statistically refitted each fold ✓
- Metrics are computed on unseen held-out data ✓

### XGBoost Walk-Forward Validation (Structure) ✅

The [`test_xgb.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/XGBoost-TN/test_xgb.py#L217-L300) walk-forward correctly refits each fold:

```python
train_df = df.iloc[:train_end_idx]             # ✓ only past
feat_df  = build_features(train_df, ...)       # ← BUT momentum leak (XGB-H2)
fold_model.fit(X_tr, y_tr)                     # ✓ refit each fold
fc_vals = iterative_forecast(fold_model, ...)  # ✓ recursive forecast
```

The structure is clean. The **only** issue is the momentum feature (XGB-H2 above), which leaks the current price into the feature vector. If momentum is fixed with `.shift(1)`, the XGBoost walk-forward would be fully clean.

### GRNN Walk-Forward Validation ✅

The [`test_grnn.py`](file:///f:/Project/TNAU/AI-MAKE/National/potato/GRNN/test_grnn.py#L197-L213) walk-forward is clean (aside from GRNN-M2 sigma locking):

```python
train  = series.iloc[:train_end_idx]   # ✓ only past data
g = GRNN(sigma=used_sigma, lag=lag)
g.fit(train.values, verbose=False)     # ✓ internal normalisation on train only
fc_vals = g.forecast(train.values, steps=len(actual))  # ✓ recursive forecast
```

---

## 📊 Impact Summary by Model

| Model | Finding | Affects Reported Metrics? | Estimated MAPE Inflation |
| :--- | :--- | :---: | :--- |
| **LSTM** | 🔴 LSTM-L1: Scaler leakage | **Yes** | ~0.5–2.0% (commodity-dependent) |
| **LSTM** | 🟡 LSTM-M3: Test in callback | No | 0% |
| **ARIMA** | 🟡 ARIMA-M1: Full refit for saved model | No | 0% |
| **GRNN** | 🟠 GRNN-H1: Full refit for saved model | No | 0% |
| **GRNN** | 🟡 GRNN-M2: Sigma locking | Slightly pessimistic | −0.5% (makes GRNN look worse) |
| **XGBoost** | 🟠 XGB-H2: Momentum leaks target | **Yes** | ~0.3–1.0% for WF metrics |

---

## ✅ Recommended Fixes (Priority Order)

### 1. Fix LSTM Scaler (CRITICAL — all 4 commodities)
Modify `data_loader.py` in each LSTM folder to accept a train cutoff and fit the scaler only on training data. Retrain and re-evaluate all 4 LSTM models.

### 2. Fix XGBoost Momentum (HIGH — all 4 commodities)
Add `.shift(1)` before `.pct_change()` in `xgb_utils.py`. Retrain and re-evaluate all 4 XGBoost models.

### 3. Verify GRNN Sigma Stability (MEDIUM)
Run a one-time experiment: re-do walk-forward with per-fold LOO-CV (slow but definitive). Compare results to current sigma-locked metrics to quantify the impact.

### 4. Clean Up LSTM Callback (LOW)
Remove `X_test` from the callback or replace with a validation split. Purely for code hygiene.

---

## 🔬 Cross-Commodity Verification

All four commodities (Potato, Onion, Tomato, Brinjal) share **identical code templates** for each model type — only the CSV filenames differ. This was verified by inspecting:

| File | Potato | Onion | Tomato | Brinjal |
| :--- | :---: | :---: | :---: | :---: |
| `lstm/utils/data_loader.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |
| `lstm/train_lstm.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |
| `ARIMA/train_national.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |
| `ARIMA/test_national.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |
| `GRNN/grnn_model.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |
| `GRNN/test_grnn.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |
| `XGBoost-TN/xgb_utils.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |
| `XGBoost-TN/test_xgb.py` | ✓ | ✓ identical pattern | ✓ identical pattern | ✓ identical pattern |

Therefore, all findings apply uniformly to **all 16 model–commodity combinations**.

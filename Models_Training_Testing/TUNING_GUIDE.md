# 🎛️ Model Tuning Guide — Vegetable Price Forecasting

> **Purpose**: This guide explains every tunable hyperparameter across all four models (ARIMA, XGBoost, GRNN, LSTM), what each parameter does, how it affects performance, and recommended tuning strategies.

---

## Table of Contents

1. [ARIMA Tuning Parameters](#1-arima-tuning-parameters)
2. [XGBoost Tuning Parameters](#2-xgboost-tuning-parameters)
3. [GRNN Tuning Parameters](#3-grnn-tuning-parameters)
4. [LSTM Tuning Parameters](#4-lstm-tuning-parameters)
5. [Common Parameters (All Models)](#5-common-parameters-all-models)
6. [Tuning Strategy & Best Practices](#6-tuning-strategy--best-practices)
7. [Evaluation Metrics Explained](#7-evaluation-metrics-explained)

---

## 1. ARIMA Tuning Parameters

**Files**: `train_arima.py`, `test_arima.py`

| Parameter | Default | Range | What It Does |
|-----------|---------|-------|--------------|
| `P_RANGE` | `range(0, 5)` | 0–7+ | Search range for **p** (AR order) — autoregressive lag terms |
| `D_RANGE` | `[1]` | 0–2 | Search range for **d** (differencing order) — stationarity |
| `Q_RANGE` | `range(0, 5)` | 0–7+ | Search range for **q** (MA order) — moving average terms |
| `TRAIN_FRAC` | `0.80` | 0.70–0.90 | Fraction of data used for training |

### Detailed Explanations

#### **p — Autoregressive (AR) Order**
- **What**: Number of past values used to predict the current value.
- **Effect of increasing**: Captures longer-term dependencies. e.g., `p=3` means today's price depends on the last 3 days.
- **Risk of too high**: Overfitting — the model memorises noise in the training data.
- **Recommendation**: Start with `range(0, 5)`. If the best model consistently picks `p=4`, expand to `range(0, 7)`.

#### **d — Differencing Order**
- **What**: How many times the series is differenced to make it stationary (remove trends).
- **How it's determined**: Automatically via ADF (Augmented Dickey-Fuller) test.
  - `d=0`: Series is already stationary (flat, no trend).
  - `d=1`: Series has a linear trend (most common for prices).
  - `d=2`: Series has a quadratic trend (rare).
- **Risk of too high**: Over-differencing removes useful signal. **Never set d > 2**.
- **Recommendation**: Let the ADF test decide. Only override if you have domain knowledge.

#### **q — Moving Average (MA) Order**
- **What**: Number of past forecast errors used to adjust predictions.
- **Effect of increasing**: Smooths out short-term noise in predictions.
- **Risk of too high**: Same as `p` — overfitting on noise.
- **Recommendation**: Same as `p`. Keep symmetrical with `p` range.

### 🎯 Tuning Workflow for ARIMA
1. Run `train_arima.py` → observe the AIC leaderboard
2. If best model is at the boundary of `P_RANGE` or `Q_RANGE`, expand the range
3. Check the evaluation report: if MAPE > 15%, consider SARIMAX (seasonal ARIMA)

---

## 2. XGBoost Tuning Parameters

**Files**: `train_xgb.py`, `test_xgb.py`, `xgb_utils.py`

### Search Grid (Auto-Tuned)

| Parameter | Default | Range | What It Does |
|-----------|---------|-------|--------------|
| `n_estimators` | `[100, 300, 500]` | 50–2000 | Number of boosting rounds (trees) |
| `max_depth` | `[3, 4, 5]` | 2–10 | Maximum depth of each tree |
| `learning_rate` | `[0.05, 0.1, 0.15]` | 0.001–0.3 | Step size shrinkage (η) |

### Fixed Parameters (Manual Tuning)

| Parameter | Default | Range | What It Does |
|-----------|---------|-------|--------------|
| `subsample` | `0.85` | 0.5–1.0 | Fraction of rows sampled per tree |
| `colsample_bytree` | `0.80` | 0.5–1.0 | Fraction of features per tree |
| `min_child_weight` | `3` | 1–10 | Minimum samples in a leaf node |
| `gamma` | `0.1` | 0–5 | Minimum loss reduction to split |
| `reg_alpha` | `0.05` | 0–1 | L1 regularisation (Lasso) |
| `reg_lambda` | `1.0` | 0–10 | L2 regularisation (Ridge) |

### Feature Engineering

| Parameter | Default | Where | What It Does |
|-----------|---------|-------|--------------|
| `LAG_FEATURES` | `[1,2,3,5,7,14,21]` | `train_xgb.py` | Which past day prices to use |
| `ROLL_WINDOWS` | `[3,7,14,21]` | `train_xgb.py` | Rolling average window sizes |

### Detailed Explanations

#### **n_estimators — Number of Trees**
- **What**: How many sequential trees (boosting rounds) are built.
- **Effect of increasing**: More capacity, better fit, but slower training.
- **Sweet spot**: 300–500 for our dataset. Combine with lower `learning_rate`.
- **Rule**: Use `n_estimators × learning_rate ≈ constant` — more trees × lower lr = better generalisation.

#### **max_depth — Tree Depth**
- **What**: Maximum depth of each individual decision tree.
- **Effect of increasing**: Trees can learn more complex patterns.
- **Risk of too high**: Overfitting. Depth 7+ almost always overfits on datasets < 1000 rows.
- **Recommendation**: 3–5 for time-series tabular data. Use 6 only with strong regularisation.

#### **learning_rate (η) — Step Size**
- **What**: How much each tree's contribution is shrunk.
- **Effect of decreasing**: More conservative learning, better generalisation, needs more trees.
- **Typical values**: `0.01` (very careful), `0.05` (balanced), `0.1` (aggressive).
- **Rule of thumb**: If MAPE is high, try `lr=0.01` with `n_estimators=1000`.

#### **subsample — Row Sampling**
- **What**: Fraction of training rows used for each tree (stochastic gradient boosting).
- **Effect of decreasing**: Adds randomness → regularisation → reduces overfitting.
- **Recommendation**: 0.7–0.9 for small datasets.

#### **colsample_bytree — Feature Sampling**
- **What**: Fraction of features considered when building each tree.
- **Effect of decreasing**: Forces model to use diverse features → reduces overfitting.
- **Recommendation**: 0.6–0.9 when you have many features (15+).

#### **min_child_weight — Minimum Leaf Samples**
- **What**: Minimum sum of instance weights needed in a child node.
- **Effect of increasing**: Prevents splits that cover very few samples → more conservative.
- **Recommendation**: 3–5 for our data size. Increase to 10 if model is overfitting.

#### **gamma — Minimum Split Gain**
- **What**: Minimum loss reduction required to make a further split.
- **Effect of increasing**: Fewer splits → simpler trees → less overfitting.
- **Recommendation**: 0–0.3 for most cases. Increase to 1+ for aggressive pruning.

#### **reg_alpha (L1) and reg_lambda (L2) — Regularisation**
- **What**: Penalties on leaf weights. L1 = drives some to zero (feature selection). L2 = shrinks all weights.
- **Effect of increasing**: Smoother predictions, less overfitting.
- **Recommendation**: Start with `reg_alpha=0.05, reg_lambda=1.0`. Increase `reg_lambda` to 5–10 for smoother forecasts.

#### **LAG_FEATURES — Past Day Lags**
- **What**: Which past prices the model can "see" (e.g., [1, 7] = yesterday and last week).
- **Adding more lags**: Captures longer-term memory. Try `[1,2,3,5,7,14,21,30]`.
- **Removing short lags**: If data has daily noise, removing lag_1 may help.

#### **ROLL_WINDOWS — Rolling Statistics**
- **What**: Window sizes for computing rolling mean and std of prices.
- **Adding larger windows** (e.g., 60, 90): Captures broader trend signals.
- **Adding smaller windows** (e.g., 3): Captures sharp, short-term reversals.

---

## 3. GRNN Tuning Parameters

**Files**: `train_grnn.py`, `test_grnn.py`, `grnn_model.py`

| Parameter | Default | Range | What It Does |
|-----------|---------|-------|--------------|
| `LAG` | `14` | 7–30 | Input window size (days of price history) |
| `sigma` | Auto (LOO-CV) | 0.01–10.0 | Bandwidth / smoothing parameter |
| `TRAIN_FRAC` | `0.80` | 0.70–0.90 | Training data fraction |

### Detailed Explanations

#### **LAG — Input Window Size**
- **What**: Number of past daily prices used as the feature vector for each prediction.
- **Effect of increasing**: More historical context, but more patterns to match against.
- **Trade-off**: Larger lag = slower training (LOO-CV is O(n²) × O(lag)).
- **Recommendation**: 14 is a good default. Try 7 for short-term, 21–30 for seasonal data.

#### **σ (Sigma) — Bandwidth / Smoothing Parameter**
- **What**: The most critical GRNN hyperparameter. Controls how much influence distant training patterns have on the prediction.
- **Small σ** (≈ data_std × 0.05): Predictions are dominated by the closest training patterns → nearly memorises training data → **overfitting**.
- **Large σ** (≈ data_std × 5.0): All training patterns have equal influence → prediction approaches the global mean → **underfitting**.
- **Auto-optimisation**: By default, σ is found by Leave-One-Out Cross-Validation (LOO-CV), which tries 30 values on a log scale.
- **Manual override**: Pass `sigma=<value>` to the GRNN constructor in `train_grnn.py`.

#### **LOO-CV Sigma Search Range** (in `grnn_model.py`)
- The search range is `[data_std × 0.05, data_std × 5.0]` over 30 log-spaced values.
- **Tuning the range**: Edit `_loo_cv_sigma()` in `grnn_model.py`:
  - Tighten to `[0.1, 2.0]` if you know σ should be in that range.
  - Expand number of search points from 30 → 50 for finer resolution.

---

## 4. LSTM Tuning Parameters

**Files**: `train_lstm.py`, `test_lstm.py`, `tune_lstm.py`

### Architecture Parameters

| Parameter | Default | Range | What It Does |
|-----------|---------|-------|--------------|
| `SEQ_LENGTH` | `30` | 10–60 | Input sequence length (time steps) |
| LSTM Layer 1 `units` | `64` | 32–256 | Neurons in first LSTM layer |
| LSTM Layer 2 `units` | `64` | 32–256 | Neurons in second LSTM layer |
| `Dropout` rate | `0.2` | 0.1–0.4 | Regularisation (fraction of neurons dropped) |
| Dense hidden `units` | `32` | 16–64 | Intermediate dense layer size |

### Training Parameters

| Parameter | Default | Range | What It Does |
|-----------|---------|-------|--------------|
| `EPOCHS` | `50` | 30–200 | Maximum training iterations |
| `BATCH_SIZE` | `32` | 16–128 | Samples per gradient update |
| `VALIDATION_SPLIT` | `0.1` | 0.1–0.2 | Fraction held out for monitoring |
| `EARLY_STOPPING_PATIENCE` | `10` | 5–15 | Epochs to wait before stopping |

### Optimizer Parameters

| Parameter | Default | Range | What It Does |
|-----------|---------|-------|--------------|
| Optimizer | `Adam` | Adam, RMSprop | Gradient descent algorithm |
| Learning rate | `0.001` | 0.0001–0.01 | Step size for weight updates |
| Loss function | `MSE` | MSE, MAE, Huber | Error metric to minimise |

### Detailed Explanations

#### **SEQ_LENGTH — Input Sequence Length**
- **What**: How many past time steps the LSTM "sees" when making a prediction.
- **Effect of increasing**: More context → captures monthly/seasonal patterns.
- **Risk**: Too long (60+) = vanishing gradient problem, slow training.
- **Recommendation**: 15–30 for daily price data. 30 captures ~1 month of context.

#### **LSTM Units — Layer Capacity**
- **What**: Number of memory cells in each LSTM layer.
- **Effect of increasing**: More capacity to learn complex patterns.
- **Risk of too high**: Overfitting (many parameters, few training samples).
- **Recommendation**: 64 is a good default. Use 128+ only with >500 training samples.

#### **Dropout — Regularisation**
- **What**: Randomly deactivates a fraction of neurons during training.
- **Effect of increasing**: Forces the network to learn redundant representations → prevents overfitting.
- **Too high** (>0.5): Network can't learn enough → underfitting.
- **Recommendation**: 0.2 is standard. Use 0.3 if train MAPE << test MAPE.

#### **BATCH_SIZE — Gradient Update Frequency**
- **What**: Number of samples processed before updating weights.
- **Smaller (16)**: Noisier gradients, better generalisation, slower training.
- **Larger (128)**: Smoother gradients, faster training, may overfit.
- **Recommendation**: 32 is a good balance. Try 16 if overfitting.

#### **EPOCHS & Early Stopping**
- **What**: Maximum number of complete passes through the training data.
- **EARLY_STOPPING_PATIENCE**: If validation loss doesn't improve for this many epochs, training stops.
- **Recommendation**: Set epochs high (100–200) and let early stopping decide. Patience 10 is safe.

#### **Learning Rate**
- **What**: Controls how much weights are adjusted per training step.
- **Too high** (>0.01): Overshoots optimal values, unstable training.
- **Too low** (<0.0001): Very slow convergence, may get stuck.
- **Recommendation**: Start with 0.001 (Adam default). If loss oscillates, try 0.0001.

#### **Loss Function**
- **MSE** (default): Penalises large errors heavily. Good for most regression.
- **MAE**: Treats all errors equally. More robust to outliers.
- **Huber**: Blend of MSE and MAE. Best for data with occasional large spikes.

#### **Using `tune_lstm.py` for Automated Tuning**
The `tune_lstm.py` script uses Keras Tuner (Hyperband) to automatically search:
- LSTM units (32–128)
- Dropout rate (0.1–0.4)
- Learning rate (0.01, 0.001, 0.0001)

Run it with: `python tune_lstm.py`

---

## 5. Common Parameters (All Models)

| Parameter | Default | Where | What It Does |
|-----------|---------|-------|--------------|
| `TRAIN_FRAC` / `TEST_FRACTION` | `0.80` / `0.20` | All train scripts | Train-test split ratio |
| `FORECAST_HORIZON` | `30` | All test scripts | Days to forecast ahead |
| `INIT_TRAIN_DAYS` | `90` | All test scripts | Minimum training window for walk-forward |
| `STEP_DAYS` | `7` | All test scripts | Days added per fold in walk-forward |

### Walk-Forward Validation Parameters

#### **FORECAST_HORIZON**
- **What**: How many days ahead each fold forecasts.
- **Shorter** (7–14): More accurate, suitable for short-term trading decisions.
- **Longer** (30–60): More practical for supply-chain planning, but higher MAPE.

#### **INIT_TRAIN_DAYS**
- **What**: Minimum number of training days before the first validation fold.
- **Recommendation**: At least 2× the forecast horizon. For 30-day horizon, use 90+.

#### **STEP_DAYS**
- **What**: How many new days are added to the training window between folds.
- **Smaller** (3–5): More folds → smoother GIF animation, more robust statistics, slower.
- **Larger** (14–30): Fewer folds → faster execution, choppier evaluation.

---

## 6. Tuning Strategy & Best Practices

### Step-by-Step Tuning Workflow

1. **Baseline**: Run each model with default parameters. Check evaluation reports.
2. **Identify issues**:
   - MAPE > 15%? Model needs more capacity or better features.
   - Train MAPE << Test MAPE (gap > 10%)? **Overfitting** — add regularisation.
   - Train MAPE ≈ Test MAPE but both high? **Underfitting** — add capacity.
3. **Tune one thing at a time**: Change one parameter, re-run, compare reports.
4. **Use the comparison report**: `train_vs_test_comparison.txt` flags overfitting automatically.

### Quick Fixes by Symptom

| Symptom | Model | Fix |
|---------|-------|-----|
| High MAPE on both train & test | ARIMA | Try SARIMAX, expand P/Q range |
| High MAPE on both train & test | XGBoost | Add features (lags, rolling), increase n_estimators |
| High MAPE on both train & test | GRNN | Increase LAG, let LOO-CV refine sigma |
| High MAPE on both train & test | LSTM | Increase units, add layers, lower lr |
| Train MAPE low, Test MAPE high | XGBoost | Increase reg_lambda (5–10), decrease max_depth |
| Train MAPE low, Test MAPE high | GRNN | Increase sigma manually |
| Train MAPE low, Test MAPE high | LSTM | Increase dropout (0.3–0.4), reduce units |
| Loss oscillating (LSTM) | LSTM | Lower learning rate to 0.0001 |
| GIF too slow | All | Reduce N_FRAMES, increase STEP_DAYS |

---

## 7. Evaluation Metrics Explained

Each model generates reports with these metrics:

| Metric | Full Name | Interpretation |
|--------|-----------|----------------|
| **RMSE** | Root Mean Squared Error | Average error magnitude (penalises large errors). Lower is better. |
| **MAE** | Mean Absolute Error | Average absolute error in ₹/Quintal. Easier to interpret than RMSE. |
| **MAPE** | Mean Absolute Percentage Error | Scale-free error (%). <10% = excellent, 10–20% = good, >20% = poor. |
| **R²** | Coefficient of Determination | Proportion of variance explained. >0.9 = excellent, 0.7–0.9 = good. |
| **MedAE** | Median Absolute Error | Median of errors. Robust to outliers (unlike MAE). |
| **MaxAE** | Maximum Absolute Error | Worst single prediction error. Flags catastrophic failures. |
| **RMSLE** | Root Mean Squared Log Error | Log-scale error. Penalises under-predictions more than over-predictions. |
| **Theil's U** | Theil's U Statistic | Comparison vs naïve (yesterday's price) forecast. <1 = model beats naïve. |

### MAPE Quality Ratings

| MAPE Range | Rating | Interpretation |
|------------|--------|----------------|
| < 5% | ★★★★★ Excellent | Publication-quality accuracy |
| 5–10% | ★★★★☆ Very Good | Reliable for decision-making |
| 10–15% | ★★★☆☆ Good | Useful with caveats |
| 15–25% | ★★☆☆☆ Fair | Rough directional guidance only |
| > 25% | ★☆☆☆☆ Poor | Model needs significant improvement |

---

> **Note**: All `TUNE:` comments in the source code point to specific parameters you can modify. Search for `TUNE:` in any model file to find all tunable parameters quickly.

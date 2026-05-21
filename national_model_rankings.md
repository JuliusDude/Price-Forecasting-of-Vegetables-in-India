# National Average Vegetable Price Forecasting Models Analysis & Rankings

This report provides a comprehensive analysis and ranking of the price forecasting models trained on **National Average** agricultural market datasets (AGMARKET 2021–2026). It evaluates four models (**LSTM**, **ARIMA**, **GRNN**, and **XGBoost**) across four major commodities (**Potato**, **Onion**, **Tomato**, and **Brinjal**) based on key accuracy metrics.

---

## 📊 Summary of Findings

1. **LSTM Leads Across All Commodities**: The Long Short-Term Memory (LSTM) deep learning model is the top-performing model for every single commodity on the national dataset, achieving **MAPEs of 3.92% to 10.76%**. Its capacity to model complex, multi-market averaged price dynamics is unmatched.
2. **ARIMA is a Strong and Consistent Runner-Up**: Classical ARIMA models consistently claim the #2 spot across all four commodities. They demonstrate excellent trade-offs between speed and accuracy, with MAPEs ranging from **7.42%** (Potato) to **26.17%** (Tomato) over 124 walk-forward folds each.
3. **GRNN Outperforms XGBoost in Most Cases**: On the national dataset, GRNN generally edges out XGBoost for the #3 position (Potato, Onion, Brinjal), with XGBoost only gaining a slight advantage on the highly volatile Tomato commodity.
4. **Tomato Remains the Most Challenging Commodity**: All models show their highest error rates on Tomato, consistent with its extreme supply-driven price volatility at the national level.

> [!NOTE]  
> **Evaluation Methodologies Differ by Model Type:**
> - **LSTM** models are evaluated on a **final testing set split** (30% held-out test set, ~575 samples) because walk-forward refitting of neural networks is computationally expensive.
> - **ARIMA, GRNN, and XGBoost** are evaluated using a rigorous **expanding-window Walk-Forward (WF) Validation** over numerous folds (124 folds for ARIMA, 257–261 folds for GRNN/XGBoost). Their reported metrics represent the **mean average performance** across all validation folds, making them highly robust against overfitting.

---

## 🥔 Potato Model Rankings

For Potato, LSTM is the clear winner with a **3.92% MAPE** and an RMSE of just **59.85 Rs/Q**. ARIMA performs very well as the runner-up at **7.42% MAPE** across 124 walk-forward folds. GRNN ranks third (9.16% MAPE), and XGBoost trails at fourth (12.00% MAPE).

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **59.85** | **40.22** | **3.92%** | -- | Test set evaluation (30% split) |
| **2** | 🥈 **ARIMA** | 98.66 | 82.87 | 7.42% | -- | WF mean (124 folds) \| Order: $(3, 1, 5)$ |
| **3** | 🥉 **GRNN** | 121.57 | 103.88 | 9.16% | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0396 |
| **4** | **XGBOOST** | 157.94 | 136.03 | 12.00% | -- | WF mean (257 folds) |

---

## 🧅 Onion Model Rankings

Onion prices at the national level exhibit strong seasonal oscillations amplified by supply disruptions. LSTM achieves a **7.84% MAPE** on the held-out test set. ARIMA ranks second with a **14.02% MAPE** across 124 folds. GRNN ranks third (15.93% MAPE), and XGBoost is fourth (21.26% MAPE).

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **171.03** | **124.23** | **7.84%** | -- | Test set evaluation (30% split) |
| **2** | 🥈 **ARIMA** | 274.78 | 232.06 | 14.02% | -- | WF mean (124 folds) \| Order: $(3, 0, 5)$ |
| **3** | 🥉 **GRNN** | 322.33 | 274.85 | 15.93% | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0482 |
| **4** | **XGBOOST** | 387.01 | 326.96 | 21.26% | -- | WF mean (257 folds) |

---

## 🍅 Tomato Model Rankings

Tomato remains the most volatile vegetable in India, with extreme price spikes driven by monsoon failures and transport disruptions. At the national level, all model errors are naturally elevated. LSTM shows strong resilience with a **10.76% MAPE**. Notably, ARIMA and XGBoost are almost neck-and-neck for the #2 and #3 spots (26.17% vs. 26.85% MAPE), with GRNN ranking fourth at **28.67% MAPE**.

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **243.24** | **185.81** | **10.76%** | -- | Test set evaluation (30% split) |
| **2** | 🥈 **ARIMA** | 625.83 | 531.70 | 26.17% | -- | WF mean (124 folds) \| Order: $(2, 0, 5)$ |
| **3** | 🥉 **XGBOOST** | 652.75 | 562.87 | 26.85% | -- | WF mean (257 folds) |
| **4** | **GRNN** | 659.94 | 568.89 | 28.67% | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0336 |

---

## 🍆 Brinjal Model Rankings

Brinjal prices at the national level show moderate, steady volatility. LSTM achieves a **8.47% MAPE** (RMSE 291.82). ARIMA is a solid second with a **15.86% MAPE**. GRNN edges out XGBoost for the third spot at **17.21% MAPE** versus XGBoost's **18.96% MAPE**.

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **291.82** | **213.18** | **8.47%** | -- | Test set evaluation (30% split) |
| **2** | 🥈 **ARIMA** | 472.41 | 387.43 | 15.86% | -- | WF mean (124 folds) \| Order: $(5, 0, 4)$ |
| **3** | 🥉 **GRNN** | 506.33 | 426.69 | 17.21% | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.1639 |
| **4** | **XGBOOST** | 545.13 | 455.90 | 18.96% | -- | WF mean (257 folds) |

---

## 🌍 Global Model Performance Comparison

Here is the global ranked table of all 16 commodity-model combinations, sorted by vegetable and accuracy (MAPE):

| Vegetable | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Potato** | LSTM | 59.85 | 40.22 | **3.92%** | -- | Test set evaluation (30% split) |
| **Potato** | ARIMA | 98.66 | 82.87 | **7.42%** | -- | WF mean (124 folds) \| Order: $(3, 1, 5)$ |
| **Potato** | GRNN | 121.57 | 103.88 | **9.16%** | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0396 |
| **Potato** | XGBOOST | 157.94 | 136.03 | **12.00%** | -- | WF mean (257 folds) |
| **Onion** | LSTM | 171.03 | 124.23 | **7.84%** | -- | Test set evaluation (30% split) |
| **Onion** | ARIMA | 274.78 | 232.06 | **14.02%** | -- | WF mean (124 folds) \| Order: $(3, 0, 5)$ |
| **Onion** | GRNN | 322.33 | 274.85 | **15.93%** | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0482 |
| **Onion** | XGBOOST | 387.01 | 326.96 | **21.26%** | -- | WF mean (257 folds) |
| **Tomato** | LSTM | 243.24 | 185.81 | **10.76%** | -- | Test set evaluation (30% split) |
| **Tomato** | ARIMA | 625.83 | 531.70 | **26.17%** | -- | WF mean (124 folds) \| Order: $(2, 0, 5)$ |
| **Tomato** | XGBOOST | 652.75 | 562.87 | **26.85%** | -- | WF mean (257 folds) |
| **Tomato** | GRNN | 659.94 | 568.89 | **28.67%** | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0336 |
| **Brinjal** | LSTM | 291.82 | 213.18 | **8.47%** | -- | Test set evaluation (30% split) |
| **Brinjal** | ARIMA | 472.41 | 387.43 | **15.86%** | -- | WF mean (124 folds) \| Order: $(5, 0, 4)$ |
| **Brinjal** | GRNN | 506.33 | 426.69 | **17.21%** | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.1639 |
| **Brinjal** | XGBOOST | 545.13 | 455.90 | **18.96%** | -- | WF mean (257 folds) |

---

## 🔍 Key Takeaways & Recommendations

> [!TIP]  
> **1. LSTM is the Undisputed Champion at the National Level**  
> Across all four commodities, LSTM achieves the lowest MAPE by a significant margin. Its ability to capture long-range temporal dependencies in nationally aggregated price series — which smooth out local noise — makes it especially effective. National-level LSTM MAPEs range from **3.92%** (Potato) to **10.76%** (Tomato).
> 
> **2. ARIMA Delivers Reliable, Lightweight Baselines**  
> ARIMA consistently earns the #2 rank. For deployment in low-resource settings (e.g., government dashboards, SMS-based advisory systems, or mobile apps without GPU), ARIMA is the recommended default. On Potato, it achieves a very competitive **7.42% MAPE** with negligible compute cost.
> 
> **3. National Aggregation Improves LSTM but Widens the Gap for Classical Models**  
> Compared to state-level (TN) models, LSTM benefits most from national aggregation — the smoothing effect of averaging across many markets reduces noise and helps the deep network generalize better. However, ARIMA, GRNN, and XGBoost show higher error rates on the national dataset for Onion and Potato compared to their TN counterparts, suggesting that the broader national price dynamics introduce additional complexity (e.g., inter-regional supply shocks) that simple models struggle to capture.
> 
> **4. Tomato Volatility Demands Ensemble or Hybrid Approaches**  
> With the best national MAPE for Tomato at **10.76%** (LSTM) and classical models exceeding **26%**, highly volatile commodities may benefit from ensemble methods (e.g., LSTM + ARIMA residual correction) or external feature augmentation (rainfall, transport cost indices, MSP announcements) to further reduce forecasting error.
> 
> **5. XGBoost May Benefit from Feature Engineering Refinement**  
> XGBoost ranks last for Potato (12.00%) and Onion (21.26%) but nearly matches ARIMA on Tomato (26.85% vs 26.17%). This inconsistency suggests that the current feature set (23 lag/rolling/momentum features) may be suboptimal for less volatile commodities where simpler autoregressive patterns dominate. Consider reducing the feature set or applying more aggressive regularization for staple crops.

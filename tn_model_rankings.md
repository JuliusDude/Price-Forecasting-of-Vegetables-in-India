# Tamil Nadu (TN) Vegetable Price Forecasting Models Analysis & Rankings

This report provides a comprehensive analysis and ranking of the price forecasting models trained on Tamil Nadu (TN) agricultural market datasets (AGMARKET 2021–2026). It evaluates four models (**LSTM**, **ARIMA**, **GRNN**, and **XGBoost**) across four major commodities (**Potato**, **Onion**, **Tomato**, and **Brinjal**) based on key accuracy metrics.

---

## 📊 Summary of Findings

1. **LSTM Dominates Across All Commodities**: The Long Short-Term Memory (LSTM) deep learning model is the top-performing model for every single commodity, achieving exceptional **MAPEs of 2.90% to 6.25%**.
2. **ARIMA is a Highly Robust Runner-Up**: Classical statistical ARIMA models consistently claim the #2 spot. They represent an outstanding balance of speed, simplicity, and accuracy, keeping MAPEs under **7.2%** for Onion and Potato.
3. **GRNN & XGBoost are Competitive but Highly Variable**: Generalized Regression Neural Networks (GRNN) and XGBoost models rank #3 and #4. While they perform well on less volatile datasets (e.g., Potato and Onion), they struggle on highly seasonal and volatile commodities like Tomato.

> [!NOTE]  
> **Evaluation Methodologies Differ by Model Type:**
> - **LSTM** models are evaluated on a **final testing set split** (e.g., $N=130$ days for Potato) because walk-forward refitting of neural networks is computationally expensive.
> - **ARIMA, GRNN, and XGBoost** are evaluated using a rigorous **expanding-window Walk-Forward (WF) Validation** over numerous folds (ranging from 33 up to 261 folds). Their reported metrics represent the **mean average performance** across all validation folds, making them highly robust against overfitting.

---

## 🥔 Potato Model Rankings

For Potato, LSTM is the clear winner with a **3.44% MAPE** and an **$R^2$ of 0.8674**. ARIMA performs extremely well as a baseline, showing a **5.63% MAPE** over 78 walk-forward validation folds.

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **122.72** | **106.41** | **3.44%** | **0.8674** | Test set evaluation ($N=130$) |
| **2** | 🥈 **ARIMA** | 270.32 | 227.43 | 5.63% | -- | WF mean (78 folds) \| Order: $(4, 1, 4)$ |
| **3** | 🥉 **GRNN** | 421.28 | 356.19 | 8.87% | -- | WF mean (75 folds) \| Lag: 14, Sigma: 0.0143 |
| **4** | **XGBOOST** | 432.70 | 373.15 | 9.50% | -- | WF mean (74 folds) |

---

## 🧅 Onion Model Rankings

Onion prices show strong seasonal cycles. LSTM achieves a stellar **2.90% MAPE** on the test set. ARIMA ranks second with a **7.20% MAPE** across 56 folds. GRNN ranks third (15.93% MAPE), and XGBoost is fourth (17.53% MAPE).

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **129.99** | **87.27** | **2.90%** | -- | Testing set metrics |
| **2** | 🥈 **ARIMA** | 329.99 | 275.86 | 7.20% | -- | WF mean (56 folds) \| Order: $(4, 1, 5)$ |
| **3** | 🥉 **GRNN** | 322.33 | 274.85 | 15.93% | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0482 |
| **4** | **XGBOOST** | 647.66 | 577.48 | 17.53% | -- | WF mean (120 folds) |

---

## 🍅 Tomato Model Rankings

Tomato is historically the most volatile vegetable in India, prone to massive supply shocks and price spikes. As a result, all errors are naturally higher. LSTM shows remarkable resilience with a **6.25% MAPE**, while XGBoost is significantly affected by the noise, ranking fourth with a **32.21% MAPE**.

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **254.31** | **182.97** | **6.25%** | -- | Testing set metrics |
| **2** | 🥈 **ARIMA** | 852.38 | 721.50 | 24.32% | -- | WF mean (51 folds) \| Order: $(1, 0, 5)$ |
| **3** | 🥉 **GRNN** | 659.94 | 568.89 | 28.67% | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0336 |
| **4** | **XGBOOST** | 964.81 | 831.73 | 32.21% | -- | WF mean (109 folds) |

---

## 🍆 Brinjal Model Rankings

Brinjal prices show steady, moderate volatility. LSTM achieves a **4.40% MAPE** (RMSE 232.53). ARIMA is a very strong performer here with a **13.63% MAPE**. XGBoost edges out GRNN for the third spot with a **15.12% MAPE**.

| Rank | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | 🏆 **LSTM** | **232.53** | **177.20** | **4.40%** | -- | Testing set metrics |
| **2** | 🥈 **ARIMA** | 608.55 | 503.77 | 13.63% | -- | WF mean (33 folds) \| Order: $(1, 0, 5)$ |
| **3** | 🥉 **XGBOOST** | 699.72 | 596.24 | 15.12% | -- | WF mean (74 folds) |
| **4** | **GRNN** | 807.30 | 673.79 | 16.98% | -- | WF mean (75 folds) \| Lag: 14, Sigma: 0.0440 |

---

## 🌍 Global Model Performance Comparison

Here is the global ranked table of all 16 commodity-model combinations, sorted by vegetable and accuracy (MAPE):

| Vegetable | Model | RMSE (Rs/Q) | MAE (Rs/Q) | MAPE (%) | $R^2$ | Evaluation Context |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Potato** | LSTM | 122.72 | 106.41 | **3.44%** | 0.8674 | Test set evaluation ($N=130$) |
| **Potato** | ARIMA | 270.32 | 227.43 | **5.63%** | -- | WF mean (78 folds) \| Order: $(4, 1, 4)$ |
| **Potato** | GRNN | 421.28 | 356.19 | **8.87%** | -- | WF mean (75 folds) \| Lag: 14, Sigma: 0.0143 |
| **Potato** | XGBOOST | 432.70 | 373.15 | **9.50%** | -- | WF mean (74 folds) |
| **Onion** | LSTM | 129.99 | 87.27 | **2.90%** | -- | Testing set metrics |
| **Onion** | ARIMA | 329.99 | 275.86 | **7.20%** | -- | WF mean (56 folds) \| Order: $(4, 1, 5)$ |
| **Onion** | GRNN | 322.33 | 274.85 | **15.93%** | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0482 |
| **Onion** | XGBOOST | 647.66 | 577.48 | **17.53%** | -- | WF mean (120 folds) |
| **Tomato** | LSTM | 254.31 | 182.97 | **6.25%** | -- | Testing set metrics |
| **Tomato** | ARIMA | 852.38 | 721.50 | **24.32%** | -- | WF mean (51 folds) \| Order: $(1, 0, 5)$ |
| **Tomato** | GRNN | 659.94 | 568.89 | **28.67%** | -- | WF mean (261 folds) \| Lag: 14, Sigma: 0.0336 |
| **Tomato** | XGBOOST | 964.81 | 831.73 | **32.21%** | -- | WF mean (109 folds) |
| **Brinjal** | LSTM | 232.53 | 177.20 | **4.40%** | -- | Testing set metrics |
| **Brinjal** | ARIMA | 608.55 | 503.77 | **13.63%** | -- | WF mean (33 folds) \| Order: $(1, 0, 5)$ |
| **Brinjal** | XGBOOST | 699.72 | 596.24 | **15.12%** | -- | WF mean (74 folds) |
| **Brinjal** | GRNN | 807.30 | 673.79 | **16.98%** | -- | WF mean (75 folds) \| Lag: 14, Sigma: 0.0440 |

---

## 🔍 Key Takeaways & Recommendations

> [!TIP]  
> **1. Use LSTM for Deep Analytical Insights**  
> If you have a server with sufficient computational resources and need the highest possible accuracy for mid-term forecasts, **LSTM** is the definitive choice. Its capacity to model long-term seasonal patterns and non-linear relationships is unmatched.
> 
> **2. Deploy ARIMA for Ultra-Fast, Light Baselines**  
> In resource-constrained environments (e.g., mobile devices, simple web apps, or APIs without GPU support), **ARIMA** should be your default model. It runs in milliseconds, handles missing values gracefully, and yields surprisingly competitive accuracy, particularly for Onion and Potato where the trend is relatively stable.
> 
> **3. Restructure Hyperparameter Tuning for GRNN & XGBoost**  
> The higher MAPEs for GRNN and XGBoost on Tomato (28.67% and 32.21% respectively) suggest they are prone to capturing noise rather than the core price signal. To deploy them successfully on highly volatile commodities, apply stricter feature engineering (e.g., adding lag variables of national market price trends or temperature indices) and increase regularization parameters.

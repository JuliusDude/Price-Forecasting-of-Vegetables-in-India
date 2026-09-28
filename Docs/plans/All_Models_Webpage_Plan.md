# 🌐 CroFu — All 32 Models Performance Web Dashboard Plan

> **Goal**: Build an interactive, glassmorphic dark-mode web dashboard webpage ([`reports/all_models_results_dashboard.html`](file:///F:/Project/TNAU/reports/all_models_results_dashboard.html)) to showcase the complete evaluation metrics, benchmark comparisons, champion selections, and AI audit verifications across **ALL 32 MODELS** (16 TN + 16 National).  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎨 Web Dashboard Architecture & Design System

```mermaid
flowchart TD
    subgraph 1. Python Generator (scripts/generate_all_models_webpage.py)
        G1[Read 32 testing_evaluation_report.csv files]
        G2[Read champions.json & AI Audit Reports]
        G3[Format JSON Data Payload]
    end

    subgraph 2. Interactive Web Dashboard UI
        H1[Hero Section: 32 Models Audited | 100% Pass | <5.5% Avg MAPE]
        C1[Interactive Filter Bar: Region, Commodity, Search Bar]
        C2[Chart 1: 32-Model Test MAPE (%) Comparison Bar Chart]
        C3[Grid Cards: 32 Individual Model Metric Cards with Champion Badges]
        C4[Data Table: Full Sortable Metrics Matrix]
        C5[AI Engineering Audit Verification Status Panel]
    end

    G1 & G2 & G3 -->|Generates Standalone Webpage| Interactive Web Dashboard UI
```

---

## 🌟 Key Features of the Web Page

1. **Complete Coverage of All 32 Models**:
   * Covers 4 Commodities (Potato, Onion, Tomato, Brinjal) $\times$ 4 Model Architectures (ARIMA, XGBoost, GRNN, LSTM) $\times$ 2 Regions (Tamil Nadu & National Average).
   * Prominently highlights the 8 **`🏆 CHAMPION`** models.

2. **Interactive Multi-Filter Controls**:
   * Filter instantly by Region (`TN`, `National`), Commodity (`Potato`, `Onion`, `Tomato`, `Brinjal`), or text search (`XGBoost`, `LSTM`, `ARIMA`, `GRNN`).

3. **Metrics Displayed for Every Model**:
   * **Test MAPE (%)** (Out-of-sample prediction accuracy)
   * **Test RMSE** (Root Mean Squared Error in Rs/Quintal)
   * **Test $R^2$ Score** (Coefficient of Determination)
   * **Train vs Test MAPE Gap** (Generalization indicator)
   * **Relative Ranking** within its crop-region benchmark group.

4. **AI Engineering Audit Verification Badges**:
   * Displays verified zero data leakage badges (`shift(+k)` positive historical lookbacks only, 100% scaler isolation, and zero prediction anomalies).

---

## 📅 Proposed Execution Roadmap

- [ ] **Step 1: Build Webpage Generator Script (`scripts/generate_all_models_webpage.py`)**:
  * Programmatically parse all 32 model output CSV files, `champions.json`, and audit reports.
  * Generate self-contained HTML page at `reports/all_models_results_dashboard.html`.

- [ ] **Step 2: Launch Web Server**:
  * Launch local HTTP web server on port `8088`.
  * Open webpage in default web browser.

- [ ] **Step 3: Verification**:
  * Verify interactive filtering, metric sorting, and responsive layout across all 32 model cards.

---

## 🔍 Verification Plan

### Automated Verification
1. Run `python scripts/generate_all_models_webpage.py` to confirm clean generation.
2. Confirm file existence: `F:\Project\TNAU\reports\all_models_results_dashboard.html`.

### Manual Verification
1. Open `http://localhost:8088/all_models_results_dashboard.html` in browser.
2. Filter by region and commodity, search by model architecture, and confirm metric card responsiveness.

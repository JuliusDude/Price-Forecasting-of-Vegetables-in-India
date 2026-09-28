# 🚀 CroFu — Ground-Up Rebuild of Model Performance Web Dashboard Plan

> **Goal**: Completely rebuild the entire web dashboard webpage ([`reports/model_performance_dashboard.html`](file:///F:/Project/TNAU/reports/model_performance_dashboard.html)) from scratch to eliminate all Chart.js canvas rendering glitches, tooltip flickering, and date alignment artifacts.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🛠️ Root Cause Analysis of Chart Glitching

1. **Canvas Lifecycle & Event Listener Collisions**:
   * Previously, `Chart.destroy()` was called on an existing canvas, but Chart.js retains bound event listeners and animation frames on the DOM `<canvas>` node, causing flickering when switching region/crop pills.
   * **Fix**: Replace the entire `<canvas>` DOM element dynamically inside a container wrapper before instantiating any new chart.

2. **Category Scale vs Time Series `{x, y}` Data Point Objects**:
   * Previously, two parallel arrays with `null` padding (`[100, 105, null, null]`) were passed to a category string scale.
   * **Fix**: Use structured `{x: "YYYY-MM-DD", y: price}` object arrays with Chart.js time adapters / explicit ISO date parsing.

3. **Date Mismatches Across Datasets**:
   * Ensure both Historical Actuals and 30-Day Forecasts use exact ISO date strings (`YYYY-MM-DD`).

---

## 🎨 New Dashboard Architecture & Design System

```mermaid
flowchart TD
    subgraph Core Generator (scripts/generate_dashboard_html.py)
        D1[Parse 32 Model Evaluation CSVs]
        D2[Parse champions.json]
        D3[Parse Historical Prices via ISO Date Formatter]
        D4[Parse target_date from crofu_forecasts.db]
    end

    subgraph Rebuilt Dashboard Layout
        H1[Hero Metric Cards: 32 Retrained, -55% Avg MAPE]
        S1[Section 1: Past vs Present Global Bar Chart]
        S2[Section 2: Region & Crop Selector + Dynamic Active Banner]
        S3[Section 3: Dedicated 4-Model Leaderboard Bar Chart]
        S4[Section 4: Dedicated 30-Day Forecast Line Chart]
        S5[Section 5: Animated Model Fitting & Walk-Forward Validation GIFs]
        S6[Section 6: Full Metrics Comparison Data Table]
    end

    D1 & D2 & D3 & D4 -->|Generates Self-Contained Dashboard| Rebuilt Dashboard Layout
```

---

## 🌟 Key Technical Improvements in the Rebuild

1. **Deterministic Canvas Re-Creation**:
   ```javascript
   function createFreshCanvas(wrapperId, canvasId) {
       const wrapper = document.getElementById(wrapperId);
       wrapper.innerHTML = `<canvas id="${canvasId}"></canvas>`;
       return document.getElementById(canvasId).getContext('2d');
   }
   ```

2. **Clean `{x: date, y: price}` Point Arrays**:
   ```javascript
   const histPoints = historyData.map(d => ({ x: d.date, y: d.price }));
   const forecastPoints = forecastData.map(d => ({ x: d.date, y: d.price }));
   ```

3. **Explicit Dual Line Datasets**:
   * **Historical Trend Line**: Solid Emerald Green (`#10b981`).
   * **30-Day Ahead Forecast Line**: Dashed Cyan (`#06b6d4`) starting seamlessly from the last historical point.

4. **Dynamic Active Context Header**:
   * Prominently displays: **`ACTIVE VIEW: NATIONAL AVERAGE — POTATO (CHAMPION: XGBOOST | 4.86% MAPE)`**

---

## 📅 Proposed Execution Roadmap

- [ ] **Step 1: Rebuild Generator Script (`scripts/generate_dashboard_html.py`)**:
  * Implement clean `{x: date, y: price}` object serialization.
  * Ensure strict date formatting and error-free dataset aggregation.

- [ ] **Step 2: Rebuild Web Page HTML/CSS/JS (`reports/model_performance_dashboard.html`)**:
  * Build responsive glassmorphic UI with Outfit typography.
  * Implement deterministic canvas recreation function `createFreshCanvas`.

- [ ] **Step 3: Verification & Local Server Launch**:
  * Regenerate HTML dashboard and open at `http://localhost:8085/model_performance_dashboard.html`.
  * Verify zero flickering, zero date overlap, and smooth pill toggling across all 8 crop-region pairs.

---

## 🔍 Verification Plan

### Automated Verification
1. Run `python scripts/generate_dashboard_html.py` to confirm zero build errors.
2. Verify HTML output file size and JSON data structure integrity.

### Manual Verification
1. Open dashboard in browser, click between Tamil Nadu and National regions, toggle all 4 crops, and confirm zero chart glitching or date misalignment.

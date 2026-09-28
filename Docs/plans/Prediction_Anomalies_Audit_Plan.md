# 🔍 CroFu — Prediction Statistical Anomaly Audit Plan

> **Goal**: Conduct a statistical anomaly audit across all 240 prediction records in `crofu_forecasts.db`. Identify any step-change discontinuities on Day 1, out-of-bounds prices relative to historical ranges, flatline predictions, or unrealistic forecast volatility.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎯 Statistical Anomaly Checks

```mermaid
flowchart TD
    subgraph 1. Day-1 Transition Discontinuity Check
        C1[Compare Last Actual Price vs Day 1 Prediction]
        C2[Flag Day 1 Price Jump > 15%]
    end

    subgraph 2. Range & Bound Violation Check
        C3[Check Min/Max Forecast vs 90-Day Historical Range]
        C4[Flag Prices Outside 0.5x Min to 1.5x Max]
    end

    subgraph 3. Trajectory Volatility & Flatline Check
        C5[Compute Standard Deviation of 30-Day Forecast]
        C6[Flag Std = 0 Flatlines & CV > 40% Oscillations]
    end

    subgraph 4. Confidence Interval Integrity
        C7[Verify lower_bound <= predicted_price <= upper_bound]
    end

    C1 & C2 & C3 & C4 & C5 & C6 & C7 --> R[Prediction Anomaly Audit Report]
```

---

## 📋 Anomaly Detection Criteria

1. **Day-1 Step-Change Discontinuity ($\Delta_{\text{Day1}}$)**:
   $$\Delta_{\text{Day1}} = \frac{|P_{t+1} - P_{\text{last}}|}{P_{\text{last}}} \times 100\%$$
   * **Threshold**: Flag if $\Delta_{\text{Day1}} > 15\%$.

2. **Historical Bounds Check ($[P_{\text{min}}, P_{\text{max}}]$)**:
   * **Threshold**: Flag if $P_{t+k} < 0.50 \times \text{Min}_{\text{hist}}$ or $P_{t+k} > 1.50 \times \text{Max}_{\text{hist}}$.

3. **Forecast Volatility & Flatline Check**:
   * **Flatline Threshold**: Flag if $\sigma_{\text{forecast}} = 0.00$.
   * **Oscillation Threshold**: Flag if Coefficient of Variation $CV = \frac{\sigma}{\mu} > 0.40$.

4. **Non-Positive Prices & Interval Consistency**:
   * Flag if $P_{t+k} \le 0$ or `lower_bound` > `predicted_price` or `upper_bound` < `predicted_price`.

---

## 📅 Execution Strategy

- [ ] **Step 1: Build Audit Script (`scripts/audit_prediction_anomalies.py`)**:
  * Programmatically inspect `crofu_forecasts.db` against historical CSV files.
  * Run statistical checks across all 8 crop-region pairs.

- [ ] **Step 2: Generate Report (`reports/prediction_anomalies_audit_report.md`)**:
  * Format clear pass/warning badges and metric tables for each crop-region pair.

- [ ] **Step 3: Remediation Strategy**:
  * Provide recommendations for any flagged anomaly.

---

## 🔍 Verification Plan

### Automated Verification
1. Run `python scripts/audit_prediction_anomalies.py`.
2. Inspect output report at `F:\Project\TNAU\reports\prediction_anomalies_audit_report.md`.

### Manual Verification
1. Verify Day-1 jump percentages and historical range bounds in generated markdown report.

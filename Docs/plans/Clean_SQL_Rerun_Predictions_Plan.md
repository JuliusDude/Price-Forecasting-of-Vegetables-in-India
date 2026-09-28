# 🧹 CroFu — SQLite Database Cleanup, Prediction Refresh & Dashboard Removal Plan

> **Goal**: Wipe stale records from `crofu_forecasts.db`, re-run fresh 30-day ahead predictions using updated Champion models, terminate the local HTTP server, and delete temporary HTML dashboard assets.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 📋 Execution Steps

### 1. Terminate Background Dashboard HTTP Server & Delete Dashboard Files
- Kill background task `task-408` (`python -m http.server 8085`).
- Remove temporary dashboard files:
  * `reports/model_performance_dashboard.html`
  * `reports/gifs/`
  * `scripts/generate_dashboard_html.py`

### 2. Clean Up SQLite Database (`app/backend/data/crofu_forecasts.db`)
- Execute Python script to run:
  ```sql
  DELETE FROM forecast_predictions;
  DELETE FROM forecast_history;
  VACUUM;
  ```

### 3. Re-run Prediction & DB Sync (`AI-MAKE/generate_cached_predictions.py`)
- Execute `python AI-MAKE/generate_cached_predictions.py`.
- Generates 30-day forecasts (240 prediction records across 8 crop-region pairs) using updated Champion models (`champions.json`).

### 4. Verify REST API Endpoints
- Run `python scripts/test_api_endpoints.py` to confirm clean database reads and valid REST responses.

---

## 🔍 Verification Plan

### Automated Verification
1. Verify SQLite table row count: `SELECT COUNT(*) FROM forecast_predictions;` (expect 240).
2. Confirm deletion of `reports/model_performance_dashboard.html`.
3. Run `python scripts/test_api_endpoints.py`.

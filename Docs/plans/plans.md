# 🥦 CroFu — Master Implementation Plan: Automated Retraining Pipeline, Database Caching & Deployment

> **Project Objective**: 
> 1. Ingest daily vegetable market data across Tamil Nadu and National Mandis without data leakage.
> 2. Retrain and evaluate ARIMA, XGBoost, GRNN, and LSTM time-series models.
> 3. Automatically select the **Champion Model** per commodity and region.
> 4. Deploy an automated **GitHub Actions** weekly retraining pipeline (runs every Sunday).
> 5. Cache 30-day ahead price predictions into a Database with **UPSERT & Prediction Evolution Tracking**.
> 6. Serve high-speed cached forecasts to the **FastAPI REST API**, **React/Capacitor Mobile App**, and **Landing Page**.

---

## 📅 End-to-End System Architecture

```mermaid
flowchart TD
    subgraph GitHub Actions Pipeline - Every Sunday
        A[Scheduled Cron Trigger: Sunday 00:00 UTC] --> B[Run Scraper & Data Ingestion]
        B --> C[Run Data Leakage Audit & Preprocessing]
        C --> D[Retrain Models - 32 Configs]
        D --> E[Select Champion Model per Crop & Region]
        E --> F[Generate 30-Day Ahead Forecasts]
        F --> G[Upload Model Checkpoints to Cloud / GitHub Artifacts]
        F --> H[Bulk UPSERT Forecasts into Database]
    end

    subgraph Database & Experiment Tracking
        H --> I[(SQLite / PostgreSQL DB)]
        I --> J[Predictions Cache Table\nUpsert latest + Log Prediction History]
    end

    subgraph FastAPI Backend & Client Apps
        I --> K[FastAPI REST Backend]
        K -->|Fast Cached JSON| L[React + Capacitor Mobile App]
        K -->|Fast Cached JSON| M[Web Landing Page]
    end
```

---

## 🛠️ Detailed Component Specifications

### Phase 1: Data Ingestion & Data Leakage Protection
- [x] Audit dataset cleaning in `AI-MAKE/cleaners/clean_tn_data.py`.
- [ ] Enforce forward-fill (`ffill()`) and causal rolling windows without `center=True` or `bfill()` look-ahead.
- [ ] Implement `data_leakage_audit.py` to ensure feature scalers (`MinMaxScaler`/`StandardScaler`) fit strictly on training splits.

---

### Phase 2: Champion Model Selection Engine
Create a automated selector (`AI-MAKE/select_champion_models.py`):
- Evaluates test-set **MAPE** and **RMSE** across all 4 model architectures (ARIMA, XGBoost, GRNN, LSTM) for:
  - **TN**: Potato, Onion, Tomato, Brinjal (4 champions)
  - **National**: Potato, Onion, Tomato, Brinjal (4 champions)
- Outputs a `champions.json` mapping each `(region, commodity)` to its winning model file and parameters.

---

### Phase 3: Database Caching & Prediction Evolution Tracking
Create DB module in `app/backend/db/` (SQLAlchemy / SQLite):

#### Database Schema: `forecast_predictions`
| Column | Type | Description |
|---|---|---|
| `id` | Integer (PK) | Primary Key |
| `region` | String | `"tn"` or `"national"` |
| `commodity` | String | `"potato"`, `"onion"`, `"tomato"`, `"brinjal"` |
| `target_date` | Date | Target forecast date ($t+1 \dots t+30$) |
| `predicted_price` | Float | Predicted price in Rs/Quintal |
| `lower_bound` | Float | Lower confidence bound |
| `upper_bound` | Float | Upper confidence bound |
| `champion_model` | String | Name of winning model (e.g. `"XGBoost"`) |
| `forecast_date` | Date | Date when prediction was generated |
| `version` | Integer | Retraining run index |
| `updated_at` | Timestamp | Last UPSERT timestamp |

#### UPSERT & Experiment Tracking Logic:
- **Upsert Rule**: When a new forecast run executes on Sunday, predictions for matching `(region, commodity, target_date)` are updated with the latest `predicted_price`.
- **Prediction Evolution Experiment**: Store historical snapshots in a `forecast_history` table so developers and apps can track how predictions for a future target date evolved over time as the date approached!

---

### Phase 4: FastAPI REST API Enhancements
#### [MODIFY] [`app/backend/main.py`](file:///F:/Project/TNAU/app/backend/main.py)
#### [NEW] [`app/backend/db.py`](file:///F:/Project/TNAU/app/backend/db.py)

New Endpoints:
- `GET /api/v1/forecast/{region}/{commodity}`: Instantly returns the cached 30-day forecast array from the DB.
- `GET /api/v1/forecast/history/{region}/{commodity}`: Returns past prediction versions for experiment tracking.
- `POST /api/v1/forecast/sync`: Secure pipeline endpoint for uploading new predictions into the DB cache.

---

### Phase 5: Automated Weekly GitHub Actions Workflow
#### [NEW] [`.github/workflows/retrain_and_deploy.yml`](file:///F:/Project/TNAU/.github/workflows/retrain_and_deploy.yml)

Workflow Trigger:
```yaml
on:
  schedule:
    - cron: '0 0 * * 0' # Every Sunday at midnight UTC
  workflow_dispatch: # Allows manual trigger anytime
```

Workflow Jobs:
1. **Checkout Code & Setup Python**: Install dependencies (`requirements.txt`).
2. **Scrape Data**: Run `Py-Data-scrapper/Data_organise.py` to ingest latest prices.
3. **Data Leakage Check**: Run `python AI-MAKE/data_leakage_audit.py`.
4. **Retrain & Evaluate**: Run master training scripts `AI-MAKE/TN/run_train.py` & `AI-MAKE/National/run_train.py`.
5. **Champion Model Selection**: Execute `AI-MAKE/select_champion_models.py`.
6. **Generate 30-Day Predictions**: Run prediction generator script.
7. **Sync to Database**: Push predictions to backend database or cloud storage.
8. **Upload Model Artifacts**: Store winning pickle/model files as GitHub Release artifacts.

---

### Phase 6: Landing Page & Mobile App Frontend Updates
- Update **Landing Page** (`Landing Page/index.html` or React app) and **Mobile App** (`app/frontend/`) to query `/api/v1/forecast/{region}/{commodity}`.
- Render interactive charts showing historical actual prices + 30-day forecast curves + prediction change indicators.

---

## 🔍 Verification Plan

### Automated Verification
- Run local workflow test: `python scripts/test_pipeline_local.py`.
- Verify database creation and UPSERT query execution.
- Validate FastAPI endpoint returns `< 20ms` cached response.

### Manual Verification
- Trigger GitHub Actions `workflow_dispatch` manually.
- Check Landing Page and Mobile App UI for live forecast rendering.

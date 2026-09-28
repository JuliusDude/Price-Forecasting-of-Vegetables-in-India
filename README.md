<div align="center">

# CroFu: Wholesale Vegetable Price Forecasting Platform in India

**End-to-End Multi-Horizon Agricultural Commodity Price Forecasting using Hybrid Statistical and Machine Learning Models**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![React](https://img.shields.io/badge/React-18-20232A?style=flat-square&logo=react&logoColor=61DAFB)](https://reactjs.org/)
[![Vite](https://img.shields.io/badge/Vite-5-646CFF?style=flat-square&logo=vite&logoColor=white)](https://vitejs.dev/)
[![Capacitor](https://img.shields.io/badge/Capacitor-6-119EFF?style=flat-square&logo=capacitor&logoColor=white)](https://capacitorjs.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-38B2AC?style=flat-square&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI%2FCD-2088FF?style=flat-square&logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

</div>

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [Data Ingestion and Leakage Prevention](#data-ingestion-and-leakage-prevention)
4. [Machine Learning and Statistical Models](#machine-learning-and-statistical-models)
5. [Champion Model Benchmark Results](#champion-model-benchmark-results)
6. [Database Schema and Caching Engine](#database-schema-and-caching-engine)
7. [REST API Specification](#rest-api-specification)
8. [Client Applications](#client-applications)
9. [Automated CI/CD Retraining Workflow](#automated-cicd-retraining-workflow)
10. [Repository Structure](#repository-structure)
11. [Installation and Environment Setup](#installation-and-environment-setup)
12. [CLI and Terminal Execution Guide](#cli-and-terminal-execution-guide)
13. [License and Citation](#license-and-citation)

---

## Executive Summary

Agricultural market prices in India exhibit severe volatility driven by seasonal monsoon cycles, perishable supply dynamics, and decentralized distribution networks. **CroFu** is an engineering platform that models and forecasts wholesale market prices from 1 to 30 days ahead across both **Tamil Nadu (State-level)** and **National (All-India)** wholesale mandis.

The platform continuously processes daily modal prices published by the **Directorate of Marketing & Inspection (DMI) / Agmarknet**, trains four distinct model families (ARIMA, XGBoost, GRNN, LSTM), selects optimal champion models using walk-forward cross-validation, caches forecasts into an optimized relational database, and serves high-throughput inferences via a FastAPI backend to mobile and desktop client applications.

### Target Commodities
- **Potato** (*Solanum tuberosum*)
- **Onion** (*Allium cepa*)
- **Tomato** (*Solanum lycopersicum*)
- **Brinjal** (*Solanum melongena*)

---

## System Architecture

The following diagram illustrates the complete end-to-end dataflow across data scraping, preprocessing, model benchmarking, caching, API serving, and client visualization layers.

```mermaid
flowchart TD
    subgraph Data_Layer["1. Data Ingestion & Preprocessing Layer"]
        A1["Agmarknet Daily Scraper\n(Py-Data-scrapper)"] --> A2["Raw Modal Price CSVs\n(Data Sets/AGMARKET)"]
        A2 --> A3["Outlier Filtering & Continuous Indexing\n(AI-MAKE/cleaners)"]
        A3 --> A4["Data Leakage Audit\n(AI-MAKE/data_leakage_audit.py)"]
    end

    subgraph ML_Layer["2. Model Training & Champion Selection Layer"]
        A4 --> B1["ARIMA Training\n(p,d,q Grid Search)"]
        A4 --> B2["XGBoost Training\n(Lag & Rolling Features)"]
        A4 --> B3["GRNN Training\n(Spread Tuning)"]
        A4 --> B4["LSTM Training\n(Sequence Windows)"]
        B1 & B2 & B3 & B4 --> B5["Walk-Forward Validation\n(Out-of-Sample MAPE / RMSE / R2)"]
        B5 --> B6["Champion Selection Engine\n(AI-MAKE/select_champion_models.py)"]
        B6 --> B7["Champion Metadata Manifest\n(AI-MAKE/champions.json)"]
    end

    subgraph Storage_Layer["3. Prediction Caching & Database Layer"]
        B7 --> C1["Batch Forecast Generator\n(generate_cached_predictions.py)"]
        C1 --> C2[("SQLite Database Cache\n(crofu_forecasts.db)")]
        C2 --> C3["Live Cache Table:\nforecast_predictions"]
        C2 --> C4["Evolution History Table:\nforecast_history"]
    end

    subgraph Serving_Layer["4. API Serving & Client Applications"]
        C3 & C4 --> D1["FastAPI REST Backend\n(app/backend/main.py)"]
        D1 -->|Low Latency JSON <15ms| E1["React + Capacitor Mobile App\n(app/frontend)"]
        D1 -->|Live Analytical Charts| E2["Web Landing Page\n(Landing Page)"]
        D1 -->|Direct SQL Query| E3["Desktop Dashboard\n(Dashboard)"]
    end
```

---

## Data Ingestion and Leakage Prevention

To ensure strict academic and production validity, data ingestion and feature engineering adhere to strict temporal boundaries.

### Temporal Integrity & Anti-Leakage Rules
1. **Causal Lag Features Only**: All auto-regressive and rolling statistics use strictly past values ($t-1, t-2, \dots, t-k$). No centered rolling windows (`center=False`) or backward filling (`bfill`) are permitted across future indices.
2. **Partition-Isolated Transformations**: Normalization scalers (`MinMaxScaler`, `StandardScaler`) are fitted strictly on training subsets and applied downstream to validation/test partitions.
3. **Temporal Walk-Forward Testing**: Evaluated using chronological expanding splits rather than randomized k-fold splits, replicating real-world sequential decision-making.

```mermaid
gantt
    title Chronological Walk-Forward Train-Test Splitting
    dateFormat  YYYY-MM-DD
    section Split 1
    Train Horizon (2021-01 to 2024-03) :done, t1, 2021-01-01, 2024-03-20
    Test Horizon  (2024-03 to 2024-09) :active, v1, 2024-03-21, 2024-09-30
    section Split 2 (Walk-Forward Expanding)
    Train Horizon (2021-01 to 2025-01) :done, t2, 2021-01-01, 2025-01-31
    Test Horizon  (2025-02 to 2025-08) :active, v2, 2025-02-01, 2025-08-31
    section Final Test Split
    Full Train History (2021-01 to 2026-04) :done, t3, 2021-01-01, 2026-04-30
    Out-of-Sample 30-Day Evaluation         :crit, v3, 2026-05-01, 2026-05-30
```

---

## Machine Learning and Statistical Models

CroFu implements four distinct modeling methodologies to capture linear, non-linear, and sequential price dynamics:

### 1. Autoregressive Integrated Moving Average (ARIMA)
- **Mathematical Formulation**: $\Phi(B)(1-B)^d X_t = \Theta(B)\epsilon_t$
- **Hyperparameter Optimization**: Automated AIC/BIC minimization to determine $(p, d, q)$ order parameters.
- **Role**: Provides baseline stability and confidence interval generation for low-volatility commodities (Potato, Onion).

### 2. Extreme Gradient Boosting (XGBoost)
- **Feature Set**:
  - Direct price lags: $t-1, t-2, t-3, t-5, t-7, t-14, t-21$
  - Rolling mean and rolling standard deviation: $W \in \{3, 7, 14, 21\}$ days
  - Calendar features: Day of week, month, day of year, cyclical sine/cosine encodings
- **Forecasting Strategy**: Recursive multi-step lookahead with dynamic lag updates.
- **Role**: Captures non-linear price volatility and demand-supply shocks during festival and monsoon seasons.

### 3. Generalized Regression Neural Network (GRNN)
- **Mathematical Formulation**: Non-parametric kernel regression based on radial basis function (RBF) kernels:
  $$\hat{Y}(x) = \frac{\sum_{i=1}^n Y_i \exp\left(-\frac{\|x - X_i\|^2}{2\sigma^2}\right)}{\sum_{i=1}^n \exp\left(-\frac{\|x - X_i\|^2}{2\sigma^2}\right)}$$
- **Hyperparameter Optimization**: Grid search optimization over kernel bandwidth $\sigma$.
- **Role**: Zero-epoch one-pass regression for non-linear time-series mapping.

### 4. Long Short-Term Memory (LSTM) Deep Learning
- **Architecture**: Multi-layer stacked LSTM network with dropout regularization and dense output projection.
- **Sequence Length**: 30-day historical window to predict step $t+1 \dots t+30$.
- **Role**: Captures long-range temporal dependencies and seasonal transitions.

---

## Champion Model Benchmark Results

Out-of-sample test results across Tamil Nadu and National wholesale markets:

| Region | Commodity | Champion Model | Test MAPE (%) | Test RMSE (Rs/Q) | Test $R^2$ | Validation Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Tamil Nadu** | Potato | **ARIMA** | **5.46%** | 297.51 | 0.6766 | Production Verified |
| **Tamil Nadu** | Onion | **ARIMA** | **7.26%** | 501.36 | 0.8549 | Production Verified |
| **Tamil Nadu** | Tomato | **GRNN** | **26.41%** | 1038.21 | 0.2490 | Production Verified |
| **Tamil Nadu** | Brinjal | **ARIMA** | **12.91%** | 695.40 | 0.3490 | Production Verified |
| **National** | Potato | **XGBoost** | **8.09%** | 139.96 | 0.8850 | Production Verified |
| **National** | Onion | **ARIMA** | **12.98%** | 361.76 | 0.7803 | Production Verified |
| **National** | Tomato | **GRNN** | **8.43%** | 238.70 | 0.4475 | Production Verified |
| **National** | Brinjal | **LSTM** | **12.79%** | 453.88 | 0.5056 | Production Verified |

*Evaluation metrics defined as:*
- $\text{MAPE} = \frac{100\%}{n} \sum_{t=1}^n \left| \frac{y_t - \hat{y}_t}{y_t} \right|$
- $\text{RMSE} = \sqrt{\frac{1}{n} \sum_{t=1}^n (y_t - \hat{y}_t)^2}$
- $R^2 = 1 - \frac{\sum (y_t - \hat{y}_t)^2}{\sum (y_t - \bar{y})^2}$

---

## Database Schema and Caching Engine

The serving infrastructure uses an embedded SQLite database (`app/backend/data/crofu_forecasts.db`) designed for sub-millisecond key-based queries and historical forecast tracking.

```mermaid
erDiagram
    forecast_predictions {
        INTEGER id PK
        TEXT region
        TEXT commodity
        TEXT target_date
        REAL predicted_price
        REAL lower_bound
        REAL upper_bound
        TEXT champion_model
        TEXT forecast_date
        TIMESTAMP updated_at
    }

    forecast_history {
        INTEGER id PK
        TEXT region
        TEXT commodity
        TEXT target_date
        REAL predicted_price
        TEXT champion_model
        TEXT forecast_date
        TIMESTAMP created_at
    }

    forecast_predictions ||--o{ forecast_history : "archives snapshot"
```

### Table Specifications

#### 1. `forecast_predictions` (Active Serving Cache)
- **Unique Constraint**: `UNIQUE(region, commodity, target_date)`
- **Behavior**: Bulk UPSERT operation during retraining runs. Ensures frontend clients receive the most up-to-date active predictions instantly without recalculating ML weights on the fly.

#### 2. `forecast_history` (Experiment & Evolution Tracking)
- **Behavior**: Appends historical prediction snapshots whenever forecasts are refreshed. Enables empirical analysis of forecast evolution as the target horizon approaches.

---

## REST API Specification

The FastAPI backend exposes standard REST endpoints for real-time and cached prediction retrieval.

### Endpoint Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health status and database connectivity check |
| `GET` | `/predict/{region}/{vegetable}?days={n}` | Generates or retrieves multi-day forecast array (1 to 30 days) |
| `GET` | `/api/v1/forecast/{region}/{commodity}` | Returns 30-day forecast directly from SQLite cache |
| `GET` | `/api/v1/forecast/history/{region}/{commodity}` | Returns historical prediction evolution records |
| `POST` | `/api/v1/forecast/sync` | Ingests new forecast array into the database cache |

### Sample Request and Response

#### Request:
```http
GET /api/v1/forecast/national/potato HTTP/1.1
Host: localhost:8000
Accept: application/json
```

#### Response:
```json
{
  "status": "success",
  "source": "database_cache",
  "region": "national",
  "commodity": "potato",
  "champion_model": "XGBoost",
  "count": 30,
  "predictions": [
    {
      "target_date": "2026-08-06",
      "predicted_price": 1085.40,
      "lower_bound": 998.20,
      "upper_bound": 1172.60
    },
    {
      "target_date": "2026-08-07",
      "predicted_price": 1092.15,
      "lower_bound": 995.10,
      "upper_bound": 1189.20
    }
  ]
}
```

---

## Client Applications

### 1. Mobile Client (`app/frontend/`)
- **Technology Stack**: React 18, Vite, Capacitor, Lucide Icons, Chart.js.
- **Capabilities**:
  - Interactive price forecast slider (1 to 30 days ahead).
  - Upper and lower 95% confidence interval visualization.
  - State vs. National market selector.
  - Light and Dark UI theme toggle with localized persistent settings.
  - Native Android packaging support via Capacitor runtime.

### 2. Web Landing Page (`Landing Page/`)
- **Technology Stack**: React, Tailwind CSS, Lenis Smooth Scroll, Framer Motion.
- **Capabilities**: Interactive API explorer, SVG price trend charts, and commodity metric comparison cards.

### 3. Desktop Analytics Dashboard (`Dashboard/`)
- **Technology Stack**: HTML5, Vanilla JavaScript, Chart.js, SQLite query engine.
- **Capabilities**: Multi-model side-by-side performance audit and tabular predictions inspector.

---

## Automated CI/CD Retraining Workflow

The platform includes a scheduled GitHub Actions workflow (`.github/workflows/retrain_and_deploy.yml`) that executes an automated retraining and verification cycle.

```mermaid
sequenceDiagram
    autonumber
    participant Cron as GitHub Actions Scheduler
    participant Runner as Ubuntu CI Runner
    participant Scraper as Agmarknet Ingestion
    participant Trainer as Model Retraining Suite
    participant Selector as Champion Selector
    participant DB as SQLite Cache

    Cron->>Runner: Trigger Weekly Pipeline (Sunday 00:00 UTC)
    Runner->>Scraper: Execute Daily Market Scrape
    Scraper-->>Runner: Return Raw Daily Price Records
    Runner->>Trainer: Retrain ARIMA, XGBoost, GRNN, LSTM Models
    Trainer-->>Runner: Generate Validation MAPE, RMSE, R2
    Runner->>Selector: Run select_champion_models.py
    Selector-->>Runner: Update champions.json
    Runner->>DB: Execute generate_cached_predictions.py (Bulk UPSERT)
    DB-->>Runner: Database Sync Complete (240 records)
    Runner->>Runner: Execute Unit Tests (test_api_endpoints.py)
```

---

## Repository Structure

```text
Price-Forecasting-of-Vegetables-in-India/
├── .github/
│   └── workflows/
│       └── retrain_and_deploy.yml       # Automated weekly CI/CD retraining workflow
├── AI-MAKE/                            # Model training, tuning, and evaluation suite
│   ├── National/                       # National model pipelines (ARIMA, XGBoost, GRNN, LSTM)
│   ├── TN/                             # Tamil Nadu model pipelines (ARIMA, XGBoost, GRNN, LSTM)
│   ├── cleaners/                       # Outlier filtering and dataset cleaning scripts
│   ├── champions.json                  # Active champion model selection manifest
│   ├── data_leakage_audit.py           # Temporal boundary and lag integrity test suite
│   ├── select_champion_models.py       # Automated multi-metric champion selection engine
│   └── generate_cached_predictions.py  # 30-day forecast batch generator and DB sync
├── app/                                # Production application stack
│   ├── backend/                        # FastAPI REST API
│   │   ├── data/crofu_forecasts.db     # SQLite forecast cache database
│   │   ├── db.py                       # SQLite database manager and UPSERT engine
│   │   ├── main.py                     # FastAPI application endpoints
│   │   └── requirements.txt            # Backend Python dependencies
│   └── frontend/                       # React + Capacitor mobile client
│       ├── android/                    # Native Android platform bridge
│       ├── src/                        # React user interface components
│       └── package.json                # Frontend Node dependencies
├── Data Sets/                          # Historical mandi market price datasets
│   └── AGMARKET/                       # Agmarknet modal price archives (2021-2026)
├── Dashboard/                          # Standalone desktop analytics dashboard
├── Docs/                               # Project technical designs, presentations & plans
│   ├── plans/                          # Historical implementation plans and task specs
│   ├── Design (1).md                   # Architectural design document
│   └── Preliminary Report.pptx         # Project presentation deck
├── GRAPHS/                             # Analytical comparison charts (State vs. National)
├── Landing Page/                       # Modern marketing and documentation showcase
├── Py-Data-scrapper/                   # Automated web scrapers for Agmarknet
├── reports/                            # Detailed AI engineering audit documentation
├── scripts/                            # Operational utility and testing scripts
│   ├── run_unbiased_model_audit.py     # Independent evaluation audit script
│   └── test_api_endpoints.py           # REST backend and database verification tests
└── README.md                           # System documentation
```

---

## Installation and Environment Setup

### 1. Prerequisites
- **Python**: Version 3.10 or higher
- **Node.js**: Version 18.0.0 or higher
- **Git**: For version control

### 2. Backend Setup
```bash
# Clone the repository
git clone https://github.com/JuliusDude/Price-Forecasting-of-Vegetables-in-India.git
cd Price-Forecasting-of-Vegetables-in-India

# Navigate to backend directory
cd app/backend

# Create and activate Python virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install required dependencies
pip install -r requirements.txt

# Launch FastAPI development server
uvicorn main:app --reload --port 8000
```
Interactive API documentation will be available at `http://localhost:8000/docs`.

### 3. Frontend Setup
```bash
# Navigate to frontend directory
cd app/frontend

# Install npm dependencies
npm install

# Start Vite development server
npm run dev
```
The frontend interface will be accessible at `http://localhost:5173`.

---

## CLI and Terminal Execution Guide

To inspect metrics, verify data integrity, or run predictions directly from the command line:

### 1. Run Data Leakage Verification
```bash
python AI-MAKE/data_leakage_audit.py
```

### 2. Benchmark All Models and Select Champions
```bash
python AI-MAKE/select_champion_models.py
```

### 3. Execute Standalone Forecasts
#### National Potato Forecast (ARIMA):
```bash
python AI-MAKE/National/potato/ARIMA/predictor_using_best_model.py --days 14
```

#### Tamil Nadu Onion Forecast (ARIMA):
```bash
python AI-MAKE/TN/onion/ARIMA/predictor_using_best_model.py --days 14
```

#### National Tomato Forecast (XGBoost):
```bash
python AI-MAKE/National/tomato/XGBoost/predictor_using_best_model.py --days 14
```

### 4. Bulk Generate Predictions and Sync Database Cache
```bash
python AI-MAKE/generate_cached_predictions.py
```

### 5. Execute Backend Verification Suite
```bash
python scripts/test_api_endpoints.py
```

---

## License and Citation

This project is licensed under the **MIT License**. See the `LICENSE` file for full terms and conditions.

If utilizing this codebase, methodologies, or benchmark datasets in academic research or technical publications, please cite:

```bibtex
@misc{crofu2026vegetableforecast,
  title={CroFu: Wholesale Vegetable Price Forecasting in India using Hybrid Statistical and Machine Learning Models},
  author={JuliusDude and Contributors},
  year={2026},
  publisher={GitHub},
  howpublished={\url{https://github.com/JuliusDude/Price-Forecasting-of-Vegetables-in-India}}
}
```

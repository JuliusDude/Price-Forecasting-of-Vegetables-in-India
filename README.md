<div align="center">

# 🥦 CroFu — Wholesale Vegetable Price Forecasting in India 📈

> **Predicting wholesale market prices 1 to 30 days ahead across Tamil Nadu and National Mandis using Time Series ML & Deep Learning models.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://reactjs.org/)
[![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev/)
[![Capacitor](https://img.shields.io/badge/Capacitor-119EFF?style=for-the-badge&logo=capacitor&logoColor=white)](https://capacitorjs.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

---

</div>

## 📌 Overview

**CroFu** is an end-to-end AI-driven price forecasting platform designed to mitigate agricultural market volatility in India. By analyzing historical arrival prices and mandi trading trends, CroFu delivers accurate **1 to 30-day ahead wholesale price predictions** for high-volume crops including **Potato, Onion, Brinjal, and Tomato**.

---

## ✨ Key Features

- **🌐 Multi-Region Support**: Forecasting for both **National (All-India)** and **State-Level (Tamil Nadu)** wholesale mandis.
- **🤖 Hybrid Model Ensemble**: Combines classic statistical models (**ARIMA**) with Gradient Boosting (**XGBoost**) and Deep Learning (**LSTM**).
- **🚀 REST API Backend**: Built with **FastAPI** to serve low-latency prediction endpoints to web and mobile apps.
- **📱 Cross-Platform Mobile App**: Powered by **Capacitor / Android** for seamless mobile access.
- **🕷️ Automated Data Scraper**: Automated daily price fetchers (`Py-Data-scrapper`) for real-time market data ingestion.

---

## 🏗️ Architecture

```
                                  ┌────────────────────────┐
                                  │   Py-Data-scrapper     │
                                  │ (Agmarknet Price Fetch)│
                                  └───────────┬────────────┘
                                              │
                                              ▼
┌───────────────────────┐         ┌────────────────────────┐
│      AI-MAKE          │────────▶│      app/backend       │
│  (ARIMA / XGBoost /   │  Model  │     (FastAPI REST)     │
│   LSTM Training)      │ Pickles └───────────┬────────────┘
└───────────────────────┘                     │
                                              │ REST API
                                              ▼
                                  ┌────────────────────────┐
                                  │   CroFu Mobile & Web   │
                                  │ (React + Capacitor App)│
                                  └────────────────────────┘
```

---

## 📁 Repository Structure

```text
├── AI-MAKE/            # Model training pipelines, hyperparameter tuning & evaluation
├── Py-Data-scrapper/    # Automated Agmarknet web scraping scripts
├── Data Sets/          # Raw and preprocessed historical market datasets
├── Model_Outputs/      # Pre-calculated forecast graphs, animations & evaluation JSONs
├── Model_Backups/      # Saved weights and trained pickle model artifacts
├── app/                # Application source code
│   ├── backend/        # FastAPI REST API serving model inferences
│   └── frontend/       # React + Capacitor mobile application
├── Docs/               # Project design specifications & presentation decks
├── scripts/            # Dataset conversion, metric extraction & maintenance scripts
└── Irrelevant/         # Archived logs, temporary files, and historical audit notes
```

---

## ⚡ Quick Start

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ (for frontend/mobile app)

### 2. Backend Setup & Run

```bash
# Clone repository
git clone https://github.com/JuliusDude/Price-Forecasting-of-Vegetables-in-India.git
cd Price-Forecasting-of-Vegetables-in-India/app/backend

# Create virtual environment & install requirements
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start FastAPI Dev Server
uvicorn main:app --reload --port 8000
```
Open interactive API docs at `http://localhost:8000/docs`.

### 3. Frontend / Mobile App Setup

```bash
cd ../frontend

# Install dependencies
npm install

# Run web dev server
npm run dev

# Run on Android Emulator
npx cap open android
```

---

## 📊 Model Evaluation & Supported Crops

| Region | Crop | Model Architecture | Forecast Horizon |
|---|---|---|---|
| **National** | Potato | ARIMA (2,1,2) / XGBoost | 1–30 Days |
| **National** | Onion | ARIMA (2,1,2) / XGBoost | 1–30 Days |
| **National** | Brinjal | ARIMA (2,1,2) / XGBoost | 1–30 Days |
| **National** | Tomato | XGBoost / LSTM | 1–30 Days |
| **Tamil Nadu** | Potato, Onion, Brinjal, Tomato | ARIMA / XGBoost Ensemble | 1–30 Days |

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com/JuliusDude/Price-Forecasting-of-Vegetables-in-India/issues).

---

## 📝 License

Distributed under the MIT License. See `LICENSE` for more information.

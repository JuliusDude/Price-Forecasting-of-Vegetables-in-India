# 🥦 CroFu — All Commodities Automated Scraping & Dataset Refresh Plan

> **Goal**: Automate data scraping for all 4 commodities (Potato, Onion, Tomato, Brinjal) from May 1 to August 5, 2026, merge into NationalAVG datasets, clean TN datasets, and update DB forecast cache.  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎯 Goal Description

Extend live scraping verification across all remaining target commodities (**Potato**, **Onion**, **Brinjal**, **Tomato**), merge the missing May 1 – August 5, 2026 daily market prices into project datasets, re-run TN dataset cleaning, and update champion models and the database forecast cache.

---

## 🛠️ Proposed Changes

### Component 1: Multi-Commodity Batch Scraping & Dataset Merging
#### [NEW] [`Py-Data-scrapper/scrape_all_commodities.py`](file:///F:/Project/TNAU/Py-Data-scrapper/scrape_all_commodities.py)
* Iterates over all 4 commodities (`potato`, `onion`, `tomato`, `brinjal`).
* Calls `AgmarknetScraper.download_report_csv()` for date window `2026-05-01` to `2026-08-05`.
* Formats records to `date, price, arrivals` and merges directly into:
  - `Data Sets/AGMARKET/NationalAVG/N_potatoes21_26.csv`
  - `Data Sets/AGMARKET/NationalAVG/N_onion21_26.csv`
  - `Data Sets/AGMARKET/NationalAVG/N_tomato21_26.csv`
  - `Data Sets/AGMARKET/NationalAVG/N_brinjal21_26.csv`

---

### Component 2: TN Data Cleaning & Forecast Synchronization
1. **TN Data Cleaning**: Re-run `AI-MAKE/cleaners/clean_tn_data.py` to apply national-scaled ratio imputation using updated National series up to August 2026.
2. **Champion Model Selection**: Re-run `python AI-MAKE/select_champion_models.py` to confirm winning models.
3. **Database Caching**: Re-run `python AI-MAKE/generate_cached_predictions.py` to upsert 30-day predictions (August 6 – September 4, 2026) into `crofu_forecasts.db`.

---

## 🔍 Verification Plan

### Automated Verification
1. **Batch Scrape Execution**: Run `python Py-Data-scrapper/scrape_all_commodities.py` and verify all 4 CSV downloads exit cleanly.
2. **Dataset Row Count Check**: Verify row counts increase from 1,946 to ~2,040 rows across all National CSV files.
3. **API Endpoint Verification**: Run `python scripts/test_api_endpoints.py` to confirm predictions are served for August 2026.

### Manual Verification
1. Check date boundaries in `N_potatoes21_26.csv`, `N_onion21_26.csv`, `N_tomato21_26.csv`, and `N_brinjal21_26.csv`.

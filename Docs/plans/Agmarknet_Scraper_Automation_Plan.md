# 🥦 CroFu — Automated Agmarknet Data Scraper Implementation Plan

> **Based on HAR Analysis**: `Collecting Info.har` (Agmarknet REST API V1)  
> **Date**: August 5, 2026  
> **Status**: Proposed for User Review  

---

## 🎯 Goal Description

Build a fully automated Python scraping engine (`Py-Data-scrapper/agmarknet_scraper.py`) that interacts directly with the official **Agmarknet REST API** (`api.agmarknet.gov.in/v1/`) discovered in the network HAR file.

This script will automate the collection of daily arrival and price reports for National & Tamil Nadu regional markets (Tomato, Potato, Onion, Brinjal) for any target date range, solve captchas programmatically, parse CSV/JSON reports, and merge updated market data into the project datasets.

---

## 🔍 HAR Analysis Findings & API Protocol Specification

From our deep analysis of `Collecting Info.har` and `All_Type_of_Report_(All_Grades)_05-08-2026_04-23-01_PM.csv`, the Agmarknet system utilizes a clean 3-step REST API sequence:

```mermaid
sequenceDiagram
    autonumber
    actor Scraper as agmarknet_scraper.py
    participant API as api.agmarknet.gov.in
    participant OCR as ddddocr / Captcha Solver

    Scraper->>API: POST /v1/captcha/generator
    API-->>Scraper: { captcha_key, captcha_image (Base64) }
    Scraper->>OCR: Pass Base64 image
    OCR-->>Scraper: Solved Text (6 chars)
    
    Scraper->>API: POST /v1/all-type-report/all-type-report-agm (Query)
    API-->>Scraper: { rows, report_access: { report_ticket } }
    
    Scraper->>API: POST /v1/all-type-report/all-type-report-agm (Export CSV)
    API-->>Scraper: Direct CSV Content
```

### Key API Specs:
1. **Captcha Endpoint**: `POST https://api.agmarknet.gov.in/v1/captcha/generator`
   * Request Payload: `{"headers": {"Content-Type": "application/json"}}`
   * Response: `{"captcha_key": "<UUID>", "captcha_image": "<BASE64_PNG>"}`
2. **Report Ticket Endpoint**: `POST https://api.agmarknet.gov.in/v1/all-type-report/all-type-report-agm`
   * Query Payload:
     ```json
     {
       "type": 1,
       "state": [],
       "district": [],
       "market": [],
       "group": [6],
       "commodity": [65],
       "period": "date",
       "from_date": "2026-05-01",
       "to_date": "2026-07-31",
       "msp": 0,
       "page": 1,
       "itemsPerPage": 10,
       "options": "3",
       "captcha": "<SOLVED_CAPTCHA>",
       "captcha_key": "<CAPTCHA_KEY>",
       "from": "/pricearrivalreportlist",
       "limit": 10
     }
     ```
   * Commodity Map: `Tomato`: `65`, `Potato`: `24`, `Onion`: `23`, `Brinjal`: `32` (Group: `6` Vegetables).
3. **Export CSV Endpoint**: `POST https://api.agmarknet.gov.in/v1/all-type-report/all-type-report-agm`
   * Export Payload:
     ```json
     {
       "type": 1,
       "state": [],
       "district": [],
       "market": [],
       "group": [6],
       "commodity": [65],
       "period": "date",
       "from_date": "2026-05-01",
       "to_date": "2026-07-31",
       "msp": 0,
       "page": 1,
       "itemsPerPage": 10,
       "options": "3",
       "from": "/pricearrivalreportlist",
       "export": true,
       "downloadformat": "csv",
       "report_ticket": "<REPORT_TICKET>"
     }
     ```
   * Response: Raw CSV file stream directly returned in body text.

---

## 🛠️ Proposed Changes

### Component 1: Scraping Engine & Captcha Solver
#### [NEW] [`Py-Data-scrapper/agmarknet_scraper.py`](file:///F:/Project/TNAU/Py-Data-scrapper/agmarknet_scraper.py)
* Built-in `AgmarknetScraper` class handling API requests, automatic retries on invalid captchas, and dataset merging.
* Automatic captcha solver using `ddddocr` library.
* Support for single date or date range scraping (`--from-date`, `--to-date`, `--commodity`, `--region`).

#### [MODIFY] [`Py-Data-scrapper/Data_organise.py`](file:///F:/Project/TNAU/Py-Data-scrapper/Data_organise.py)
* Update to automatically trigger `agmarknet_scraper.py` for automated data refreshes.

---

## 🔍 Verification Plan

### Automated Verification
1. **Scraper Test**: Execute `python Py-Data-scrapper/agmarknet_scraper.py --commodity tomato --from-date 2026-05-01 --to-date 2026-07-31` to test live data retrieval.
2. **CSV Comparison**: Verify downloaded data against sample CSV [`All_Type_of_Report_(All_Grades)_05-08-2026_04-23-01_PM.csv`](file:///F:/Project/TNAU/All_Type_of_Report_(All_Grades)_05-08-2026_04-23-01_PM.csv).

### Manual Verification
1. Inspect saved dataset files in `Data Sets/AGMARKET/NationalAVG/` to ensure seamless row merging and date formatting.

"""
agmarknet_scraper.py
====================
Automated Agmarknet Daily Market Data Scraper utilizing official REST API endpoints:
- Captcha Generator: POST https://api.agmarknet.gov.in/v1/captcha/generator
- Report Ticket Query: POST https://api.agmarknet.gov.in/v1/all-type-report/all-type-report-agm
- Export CSV Stream: POST https://api.agmarknet.gov.in/v1/all-type-report/all-type-report-agm (export=true)

Supports automatic OCR captcha solving (ddddocr), retries, and direct CSV dataset merging.
"""

import os
import sys
import json
import time
import base64
import io
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import requests

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

# Commodity ID Mapping (Agmarknet Group 6 - Vegetables)
COMMODITY_MAP = {
    "tomato": 65,
    "potato": 24,
    "potatoes": 24,
    "onion": 23,
    "brinjal": 32
}

API_CAPTCHA_URL = "https://api.agmarknet.gov.in/v1/captcha/generator"
API_REPORT_URL  = "https://api.agmarknet.gov.in/v1/all-type-report/all-type-report-agm"

DEFAULT_HEADERS = {
    "accept": "application/json, text/plain, */*",
    "content-type": "application/json",
    "origin": "https://agmarknet.gov.in",
    "referer": "https://agmarknet.gov.in/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36"
}


class AgmarknetScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        self._ocr = None

    def _get_ocr(self):
        if self._ocr is None:
            try:
                import ddddocr
                self._ocr = ddddocr.DdddOcr(show_ad=False)
            except Exception as e:
                print(f"  [WARN] Could not initialize ddddocr: {e}")
                self._ocr = False
        return self._ocr

    def fetch_captcha(self) -> tuple[str, str] | None:
        """Fetch fresh captcha_key and base64 captcha_image."""
        try:
            r = self.session.post(API_CAPTCHA_URL, json={"headers": {"Content-Type": "application/json"}}, timeout=15)
            if r.status_code == 200:
                data = r.json()
                return data.get("captcha_key"), data.get("captcha_image")
        except Exception as e:
            print(f"  [ERROR] Captcha fetch failed: {e}")
        return None

    def solve_captcha(self, img_b64: str) -> str:
        """Solve Base64 PNG captcha using ddddocr."""
        ocr = self._get_ocr()
        if not ocr:
            raise RuntimeError("OCR engine not available. Please install ddddocr.")
        
        img_bytes = base64.b64decode(img_b64)
        solved_text = ocr.classification(img_bytes)
        return str(solved_text).strip()

    def download_report_csv(
        self,
        commodity_name: str,
        from_date: str,
        to_date: str,
        state_ids: list[int] = None,
        max_retries: int = 5
    ) -> str | None:
        """
        Executes query & export sequence to download CSV report string.
        `from_date` and `to_date` must be YYYY-MM-DD strings.
        """
        comm_key = commodity_name.lower().strip()
        comm_id = COMMODITY_MAP.get(comm_key)
        if not comm_id:
            raise ValueError(f"Unknown commodity '{commodity_name}'. Supported: {list(COMMODITY_MAP.keys())}")

        state_list = state_ids if state_ids else []

        print(f"\n[Scraper] Requesting report for {commodity_name.upper()} ({from_date} to {to_date})...")

        for attempt in range(1, max_retries + 1):
            captcha_data = self.fetch_captcha()
            if not captcha_data:
                time.sleep(1)
                continue

            captcha_key, captcha_b64 = captcha_data
            try:
                captcha_code = self.solve_captcha(captcha_b64)
            except Exception as e:
                print(f"  Attempt {attempt}/{max_retries}: OCR solve error ({e})")
                time.sleep(1)
                continue

            # Query Payload
            query_payload = {
                "type": 1,
                "state": state_list,
                "district": [],
                "market": [],
                "group": [6],
                "commodity": [comm_id],
                "period": "date",
                "from_date": from_date,
                "to_date": to_date,
                "msp": 0,
                "page": 1,
                "itemsPerPage": 10,
                "options": "3",
                "captcha": captcha_code,
                "captcha_key": captcha_key,
                "from": "/pricearrivalreportlist",
                "limit": 10
            }

            try:
                r_query = self.session.post(API_REPORT_URL, json=query_payload, timeout=20)
                if r_query.status_code == 200:
                    res_json = r_query.json()
                    if res_json.get("success"):
                        report_ticket = res_json.get("report_access", {}).get("report_ticket")
                        print(f"  [OK] Solved Captcha '{captcha_code}' -> Received Report Ticket: {report_ticket[:12]}...")

                        # Export Payload
                        export_payload = {
                            "type": 1,
                            "state": state_list,
                            "district": [],
                            "market": [],
                            "group": [6],
                            "commodity": [comm_id],
                            "period": "date",
                            "from_date": from_date,
                            "to_date": to_date,
                            "msp": 0,
                            "page": 1,
                            "itemsPerPage": 10,
                            "options": "3",
                            "from": "/pricearrivalreportlist",
                            "export": True,
                            "downloadformat": "csv",
                            "report_ticket": report_ticket
                        }

                        r_export = self.session.post(API_REPORT_URL, json=export_payload, timeout=30)
                        if r_export.status_code == 200 and len(r_export.text) > 100:
                            print(f"  [SUCCESS] Downloaded CSV report ({len(r_export.text)} bytes)")
                            return r_export.text
                    else:
                        msg = res_json.get("message", "Unknown error")
                        print(f"  Attempt {attempt}/{max_retries}: Query returned error ('{msg}')")
            except Exception as e:
                print(f"  Attempt {attempt}/{max_retries}: Network error ({e})")

            time.sleep(1.5)

        print(f"  [FAIL] Exceeded {max_retries} attempts for {commodity_name}")
        return None

    def parse_report_csv(self, csv_text: str) -> pd.DataFrame:
        """Parse Agmarknet exported CSV text into clean DataFrame."""
        lines = csv_text.strip().splitlines()
        header_idx = None
        for i, line in enumerate(lines[:10]):
            if "Commodity Group" in line or "Commodity" in line or "Date" in line:
                header_idx = i
                break

        if header_idx is not None:
            csv_data = "\n".join(lines[header_idx:])
            df = pd.read_csv(io.StringIO(csv_data))
        else:
            df = pd.read_csv(io.StringIO(csv_text))

        # Standardize columns
        col_rename = {}
        for c in df.columns:
            c_clean = str(c).strip().lower()
            if "date" in c_clean:
                col_rename[c] = "date"
            elif "modal" in c_clean and "price" in c_clean:
                col_rename[c] = "price"
            elif "arrival" in c_clean and "quantity" in c_clean:
                col_rename[c] = "arrivals"
            elif "min" in c_clean and "price" in c_clean:
                col_rename[c] = "min_price"
            elif "max" in c_clean and "price" in c_clean:
                col_rename[c] = "max_price"

        df = df.rename(columns=col_rename)
        df["date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=True)
        if "price" in df.columns:
            df["price"] = pd.to_numeric(df["price"], errors="coerce")
        if "arrivals" in df.columns:
            df["arrivals"] = pd.to_numeric(df["arrivals"], errors="coerce")

        df = df.dropna(subset=["date", "price"]).sort_values("date").reset_index(drop=True)
        return df


def merge_scraped_data(new_df: pd.DataFrame, target_csv_path: Path):
    """Merge newly scraped data with existing dataset without duplicates."""
    if not target_csv_path.exists():
        new_df.to_csv(target_csv_path, index=False)
        print(f"Created new dataset file: {target_csv_path} ({len(new_df)} rows)")
        return

    old_df = pd.read_csv(target_csv_path)
    old_df["date"] = pd.to_datetime(old_df["date"], errors="coerce", dayfirst=True)
    
    combined = pd.concat([old_df, new_df], ignore_index=True)
    combined = combined.drop_duplicates(subset=["date"], keep="last").sort_values("date").reset_index(drop=True)
    combined["date"] = combined["date"].dt.strftime("%d-%m-%Y")
    combined.to_csv(target_csv_path, index=False)
    print(f"Updated dataset {target_csv_path.name}: {len(old_df)} -> {len(combined)} rows")


def main():
    parser = argparse.ArgumentParser(description="Agmarknet Data Scraper Automation")
    parser.add_argument("--commodity", type=str, default="tomato", choices=["tomato", "potato", "onion", "brinjal"])
    parser.add_argument("--from-date", type=str, default="2026-05-01", help="YYYY-MM-DD")
    parser.add_argument("--to-date", type=str, default=datetime.now().strftime("%Y-%m-%d"), help="YYYY-MM-DD")
    parser.add_argument("--state", type=int, default=None, help="State ID (e.g., 31 for Tamil Nadu)")
    parser.add_argument("--output", type=str, default=None, help="Output CSV path")
    args = parser.parse_args()

    state_list = [args.state] if args.state is not None else None
    scraper = AgmarknetScraper()
    csv_text = scraper.download_report_csv(args.commodity, args.from_date, args.to_date, state_ids=state_list)

    if csv_text:
        df = scraper.parse_report_csv(csv_text)
        region_label = f"State-{args.state}" if args.state else "National"
        print(f"\nSuccessfully parsed {len(df)} daily price records for {args.commodity.upper()} ({region_label})")
        print(df.head())

        out_name = f"{args.commodity}_tn_scraped.csv" if args.state == 31 else f"{args.commodity}_scraped.csv"
        out_path = Path(args.output) if args.output else BASE_DIR / out_name
        df.to_csv(out_path, index=False)
        print(f"\n[Saved] Scraped report saved to {out_path}")



if __name__ == "__main__":
    main()

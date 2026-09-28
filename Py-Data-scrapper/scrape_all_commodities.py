"""
scrape_all_commodities.py
=========================
Batch Scraper Runner for all target commodities (Potato, Onion, Tomato, Brinjal).
Scrapes daily market data from May 1 to August 5, 2026 using AgmarknetScraper API,
parses records, and merges directly into project NationalAVG CSV datasets.
"""

import sys
import time
from datetime import datetime
from pathlib import Path
import pandas as pd

THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parent

sys.path.insert(0, str(THIS_DIR))
from agmarknet_scraper import AgmarknetScraper

COMMODITY_DATASET_MAP = {
    "potato": PROJECT_ROOT / "Data Sets" / "AGMARKET" / "NationalAVG" / "N_potatoes21_26.csv",
    "onion": PROJECT_ROOT / "Data Sets" / "AGMARKET" / "NationalAVG" / "N_onion21_26.csv",
    "tomato": PROJECT_ROOT / "Data Sets" / "AGMARKET" / "NationalAVG" / "N_tomato21_26.csv",
    "brinjal": PROJECT_ROOT / "Data Sets" / "AGMARKET" / "NationalAVG" / "N_brinjal21_26.csv"
}

FROM_DATE = "2026-05-01"
TO_DATE = datetime.now().strftime("%Y-%m-%d")


def run_batch_scrape():
    print("=" * 70)
    print(f"  🚀 BATCH AGMARKNET SCRAPER RUNNER ({FROM_DATE} to {TO_DATE})")
    print("=" * 70)

    scraper = AgmarknetScraper()
    results = {}

    for commodity, csv_path in COMMODITY_DATASET_MAP.items():
        print(f"\n🥦 Processing Commodity: {commodity.upper()}")
        print(f"   Target Dataset: {csv_path}")

        try:
            csv_text = scraper.download_report_csv(commodity, FROM_DATE, TO_DATE, max_retries=6)
            if csv_text:
                df = scraper.parse_report_csv(csv_text)
                if not df.empty:
                    print(f"   [OK] Downloaded & parsed {len(df)} records for {commodity.upper()}")

                    # Format columns to date, arrivals, price
                    df_out = pd.DataFrame({
                        "date": df["date"].dt.strftime("%d-%m-%Y"),
                        "arrivals": df["arrivals"] if "arrivals" in df.columns else 0.0,
                        "price": df["price"]
                    })

                    # Merge with target dataset
                    if csv_path.exists():
                        old_df = pd.read_csv(csv_path)
                        old_count = len(old_df)

                        combined = pd.concat([old_df, df_out], ignore_index=True)
                        combined["_dt"] = pd.to_datetime(combined["date"], errors="coerce", dayfirst=True)
                        combined = combined.dropna(subset=["_dt"]).drop_duplicates(subset=["_dt"], keep="last")
                        combined = combined.sort_values("_dt").drop(columns=["_dt"]).reset_index(drop=True)

                        combined.to_csv(csv_path, index=False)
                        new_count = len(combined)
                        added = new_count - old_count
                        print(f"   🎉 SUCCESS: Updated {csv_path.name} ({old_count} -> {new_count} rows, +{added} new rows)")
                        results[commodity] = {"status": "success", "rows_added": added, "total_rows": new_count}
                    else:
                        df_out.to_csv(csv_path, index=False)
                        print(f"   🎉 SUCCESS: Created {csv_path.name} ({len(df_out)} rows)")
                        results[commodity] = {"status": "success", "rows_added": len(df_out), "total_rows": len(df_out)}
                else:
                    print(f"   ⚠️ Warning: Empty report returned for {commodity.upper()}")
                    results[commodity] = {"status": "empty", "rows_added": 0}
            else:
                print(f"   ❌ Failed to download report for {commodity.upper()}")
                results[commodity] = {"status": "failed", "rows_added": 0}
        except Exception as e:
            print(f"   ❌ Error processing {commodity.upper()}: {e}")
            results[commodity] = {"status": "error", "error": str(e)}

        time.sleep(2)

    print("\n" + "=" * 70)
    print("  BATCH SCRAPING SUMMARY")
    print("=" * 70)
    for c, res in results.items():
        st = res["status"]
        if st == "success":
            print(f"  • {c.upper():<10}: {res['rows_added']} new rows added (Total: {res['total_rows']} rows)")
        else:
            print(f"  • {c.upper():<10}: {st}")

    return 0


if __name__ == "__main__":
    sys.exit(run_batch_scrape())

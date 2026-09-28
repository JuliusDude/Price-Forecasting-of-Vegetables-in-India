"""
test_api_endpoints.py
======================
Tests the database-cached REST API functions in FastAPI directly.
"""

import sys
from pathlib import Path

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "app" / "backend"))

import main

def test_db_endpoints():
    print("=" * 70)
    print("  [TEST] TESTING FASTAPI DB-CACHED REST ENDPOINT FUNCTIONS")
    print("=" * 70)

    # Test 1: GET /api/v1/forecast/tn/potato
    data = main.get_db_cached_forecast("tn", "potato")
    print(f"\n1. get_db_cached_forecast('tn', 'potato'):")
    print(f"   Status: {data.get('status')}")
    print(f"   Source: {data.get('source')}")
    print(f"   Champion Model: {data.get('champion_model')}")
    print(f"   Forecast Count: {data.get('count')}")
    print(f"   First prediction: {data['predictions'][0]['target_date']} -> Rs {data['predictions'][0]['predicted_price']}")

    # Test 2: GET /api/v1/forecast/history/tn/potato
    data_h = main.get_forecast_history("tn", "potato")
    print(f"\n2. get_forecast_history('tn', 'potato'):")
    print(f"   History Count: {data_h.get('history_count')}")

    # Test 3: GET /api/v1/forecast/national/tomato
    data_n = main.get_db_cached_forecast("national", "tomato")
    print(f"\n3. get_db_cached_forecast('national', 'tomato'):")
    print(f"   Champion Model: {data_n.get('champion_model')}")
    print(f"   First prediction: {data_n['predictions'][0]['target_date']} -> Rs {data_n['predictions'][0]['predicted_price']}")

    print("\n  [SUCCESS] ALL FASTAPI DB ENDPOINT FUNCTIONS TESTED SUCCESSFULLY!")

if __name__ == "__main__":
    test_db_endpoints()

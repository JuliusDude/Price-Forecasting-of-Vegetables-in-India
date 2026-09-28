import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

"""
Sanity check on cleaned data: spot outliers, check imputed price plausibility.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import pandas as pd
import os

CLEAN_DIR = r"f:\Project\TNAU\AI-MAKE\cleaned"

for veg in ["tomato", "onion", "potato", "brinjal"]:
    path = os.path.join(CLEAN_DIR, f"TN_{veg}_clean.csv")
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])

    print(f"\n{'='*55}")
    print(f"  {veg.upper()}")
    print(f"{'='*55}")
    print(f"  Total rows : {len(df)}")
    print(f"  Observed   : {(~df['imputed']).sum()}")
    print(f"  Imputed    : {df['imputed'].sum()}")

    # Price percentiles
    pctiles = df["price"].quantile([0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99])
    print(f"  Price percentiles:")
    for p, v in pctiles.items():
        print(f"    p{int(p*100):>3}: {v:.0f}")

    # Suspicious low prices (< 500 Rs/Quintal is unusual for any veg 2021+)
    low = df[df["price"] < 500]
    if len(low) > 0:
        print(f"  [!] {len(low)} rows with price < 500 Rs/Q:")
        print(f"      imputed breakdown: {low['imputed'].value_counts().to_dict()}")
        print(f"      date range of lows: {low['date'].min().date()} to {low['date'].max().date()}")
        print(f"      impute methods: {low['impute_method'].value_counts().to_dict()}")

    # Suspicious high prices (> 8000 unusual)
    high = df[df["price"] > 8000]
    if len(high) > 0:
        print(f"  [!] {len(high)} rows with price > 8000 Rs/Q")
        print(f"      imputed breakdown: {high['imputed'].value_counts().to_dict()}")

    # Check year coverage
    df["year"] = df["date"].dt.year
    yr_grp = df.groupby("year").agg(
        days=("price","count"),
        imputed_days=("imputed","sum"),
        mean_price=("price","mean")
    )
    yr_grp["imputed_pct"] = (yr_grp["imputed_days"] / yr_grp["days"] * 100).round(1)
    yr_grp["mean_price"]  = yr_grp["mean_price"].round(0)
    print(f"\n  Year summary:")
    print(yr_grp.to_string())

print("\nDone.")

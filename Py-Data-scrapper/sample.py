
from pathlib import Path

import pandas as pd


COLUMN_NAMES = [
    "category",
    "commodity",
    "date",
    "arrivals",
    "arrivals_unit",
    "price",
    "price_unit",
]

OUTPUT_FILES = {
    "tomato": "tomato21_26.csv",
    "potato": "potatoes21_26.csv",
    "potatoes": "potatoes21_26.csv",
    "brinjal": "brinjal21_26.csv",
    "onion": "onion21_26.csv",
}


def read_agmarket_csv(csv_path: Path) -> pd.DataFrame:
    frame = pd.read_csv(csv_path)
    if "commodity" not in frame.columns:
        frame = pd.read_csv(csv_path, header=None, names=COLUMN_NAMES)
    return frame


def split_commodities() -> None:
    base_dir = Path(__file__).resolve().parents[1]
    input_dir = base_dir / "Data Sets" / "AGMARKET" / "ORIGINAL" 

    #input_dir = r"F:\Project\TNAU\Data Sets\AGMARKET\ORIGINAL"
    frames = []
    for csv_path in sorted(input_dir.glob("*.csv")):
        frames.append(read_agmarket_csv(csv_path))
    print("Hello")
    if not frames:
        raise FileNotFoundError(f"No CSV files found in {input_dir}")

    combined = pd.concat(frames, ignore_index=True)
    combined["commodity"] = combined["commodity"].astype(str).str.strip()
    combined["_commodity_key"] = combined["commodity"].str.lower()
    combined["_date"] = pd.to_datetime(combined["date"], errors="coerce", dayfirst=True)

    for commodity_key, output_name in OUTPUT_FILES.items():
        commodity_rows = combined[combined["_commodity_key"] == commodity_key].copy()
        if commodity_rows.empty:
            continue

        if commodity_rows["_date"].notna().any():
            commodity_rows = commodity_rows.sort_values(["_date", "commodity"])

        output_path = base_dir / "Data Sets" / "AGMARKET" / "NationalAVG" / output_name
        commodity_rows = commodity_rows.drop(columns=["_commodity_key", "_date"])
        commodity_rows.to_csv(output_path, index=False)
        print(f"Wrote {len(commodity_rows)} rows to {output_path}")


if __name__ == "__main__":
    split_commodities()

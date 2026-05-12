import pandas as pd
import os

# Read the CSV file
input_file = r'f:\Project\TNAU\Data Sets\AGMARKET\TN-ModalPirce2126.csv'
output_dir = r'f:\Project\TNAU\Data Sets\AGMARKET\TN-DATAAVG'

# Read CSV, skipping the first row (title row)
df = pd.read_csv(input_file, skiprows=1)

print("Original columns:", df.columns.tolist())
print("Shape before:", df.shape)

# Columns to keep: Date, Arrival Quantity, Modal Price
columns_to_keep = ['Date', 'Arrival Quantity 01-01-2021 to 30-04-2026', 'Modal Price 01-01-2021 to 30-04-2026']

# Get unique commodities (excluding NaN)
commodities = df['Commodity'].dropna().unique()
print(f"\nCommodities found: {commodities}")

# Create output directory if it doesn't exist
os.makedirs(output_dir, exist_ok=True)

# Split by commodity and save
for commodity in commodities:
    commodity_df = df[df['Commodity'] == commodity][columns_to_keep].copy()
    
    # Convert commodity name to lowercase for filename
    filename = f'{commodity.lower()}21_26.csv'
    output_path = os.path.join(output_dir, filename)
    
    # Save without index
    commodity_df.to_csv(output_path, index=False)
    print(f"Created: {filename} with {len(commodity_df)} rows")

print("\nAll commodities split and saved to TN-DATAAVG successfully!")

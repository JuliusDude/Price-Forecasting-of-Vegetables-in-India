import pandas as pd
import os
import glob

# Source and output directories
original_dir = r'f:\Project\TNAU\Data Sets\AGMARKET\ORIGINAL'
output_dir = r'f:\Project\TNAU\Data Sets\AGMARKET\NationalAVG'

# Get all CSV files from ORIGINAL folder
csv_files = glob.glob(os.path.join(original_dir, '*.csv'))
print(f"Found {len(csv_files)} CSV files in ORIGINAL folder")

# Dictionary to store combined data by commodity
commodity_data = {}

# Process each CSV file
for csv_file in csv_files:
    filename = os.path.basename(csv_file)
    print(f"\nProcessing: {filename}")
    
    # Define column names (ORIGINAL folder files don't have headers)
    column_names = ['Commodity Group', 'Commodity', 'Date', 'Arrival Quantity', 'Arrival Unit', 'Modal Price', 'Price Unit']
    
    # Read CSV without header
    df = pd.read_csv(csv_file, header=None, names=column_names)
    print(f"  Shape: {df.shape}")
    
    # Columns to keep: Date, Arrival Quantity, Modal Price
    columns_to_keep = ['Date', 'Arrival Quantity', 'Modal Price']
    
    # Get unique commodities (excluding NaN)
    commodities = df['Commodity'].dropna().unique()
    
    # Split by commodity and accumulate data
    for commodity in commodities:
        commodity_df = df[df['Commodity'] == commodity][columns_to_keep].copy()
        
        if commodity not in commodity_data:
            commodity_data[commodity] = []
        
        commodity_data[commodity].append(commodity_df)
        print(f"  - {commodity}: {len(commodity_df)} rows")

# Create output directory if it doesn't exist
os.makedirs(output_dir, exist_ok=True)

# Combine and save each commodity
print(f"\n\nSaving combined commodity files to NationalAVG...")
for commodity, dataframes in commodity_data.items():
    combined_df = pd.concat(dataframes, ignore_index=True)
    
    # Convert commodity name to lowercase for filename
    filename = f'{commodity.lower()}21_26.csv'
    output_path = os.path.join(output_dir, filename)
    
    # Save without index
    combined_df.to_csv(output_path, index=False)
    print(f"Created: {filename} with {len(combined_df)} total rows")

print("\nAll commodities from ORIGINAL folder split and saved to NationalAVG successfully!")

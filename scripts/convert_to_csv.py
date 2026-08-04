import csv

# Read from CEDA.txt
with open('Data Sets/AGMARKET/CEDA.txt', 'r') as f:
    data_stream = f.read().strip()

# Split by comma
values = data_stream.split(',')
print(f'Total values: {len(values)}')

# Group into rows of 5
rows = []
for i in range(0, len(values), 5):
    if i + 4 < len(values):
        row = values[i:i+5]
        rows.append(row)

# Alternative: include partial row if it exists
if len(values) % 5 != 0:
    remaining = len(values) % 5
    rows.append(values[-remaining:])

print(f'Rows to write: {len(rows)}')

# Write to CSV
with open('Data Sets/AGMARKET/CEDA.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    # Write header
    writer.writerow(['Date', 'High', 'Low', 'Close', 'Change'])
    # Write data rows
    writer.writerows(rows)

print(f'Successfully created CEDA.csv with {len(rows)} data rows')
print(f'First 3 rows:')
for i, row in enumerate(rows[:3]):
    print(f'  {row}')

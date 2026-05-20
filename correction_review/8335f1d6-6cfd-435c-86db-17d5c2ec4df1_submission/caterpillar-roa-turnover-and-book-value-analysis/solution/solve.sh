#!/usr/bin/env bash
set -euo pipefail
pip install -q pandas openpyxl

python3 << 'EOF'
import pandas as pd
from pathlib import Path

# Load Excel files
bal = pd.read_excel("/app/data/Caterpillar Balance Sheet.xlsx")
inc = pd.read_excel("/app/data/Caterpillar Income Statement.xlsx")

# Clean up headers and indexes
for df in (bal, inc):
    df.columns = df.columns.str.strip()
    df.set_index(df.columns[0].strip(), inplace=True)
    df.index = df.index.str.strip()

#  Helper to safely extract a numeric scalar 
def get_value(df, row_label, col_label):
    matches = df.index[df.index.str.lower().str.strip() == row_label.lower().strip()]
    value = df.loc[matches, col_label]
    if isinstance(value, pd.Series):
        value = value.iloc[0]
    return float(value)

# Extract needed data 
ta_2023 = get_value(bal, "Total Assets", "2023")
ta_2024 = get_value(bal, "Total Assets", "2024")
ni_2024 = get_value(inc, "Net Income Available to Common Stockholders", "2024")
tr_2024 = get_value(inc, "Total Revenue", "2024")
te_2024 = get_value(bal, "Total Equity", "2024")
waso_2024 = get_value(inc, "Basic Weighted Average Shares Outstanding", "2024")

#  Calculations 
avg_total_assets = (ta_2023 + ta_2024) / 2
roa = (ni_2024 / avg_total_assets) * 100             
asset_turnover = tr_2024 / avg_total_assets           
bvps = te_2024 / waso_2024                           

#  Write results rounded to two decimal places 
Path("/app/results.txt").write_text(f"{roa:.2f},{asset_turnover:.2f},{bvps:.2f}")
EOF

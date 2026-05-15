#!/bin/bash

pip install -q pandas

python3 - << 'PYTHON_EOF'
from pathlib import Path
import pandas as pd
import re

data_dir = Path('/app/data')
out = Path('/app/results.txt')

def parse_value(val):
    s = str(val).strip().replace(',', '').replace('$', '').replace(' ', '')
    return float(re.sub(r'[^\d.-]', '', s)) if not pd.isna(val) else None

def find_value(df, pattern, date_col):
    if isinstance(pattern, list):
        mask = pd.Series([True] * len(df))
        for p in pattern:
            mask &= df['Line Item'].str.contains(p, case=False, na=False, regex=True)
        row = df[mask]
    else:
        row = df[df['Line Item'].str.contains(pattern, case=False, na=False, regex=True)]
    if not row.empty:
        val = parse_value(row.iloc[0][date_col])
        if val is not None:
            return val
    return None

def load_csv(pattern):
    file = next(data_dir.glob(pattern), None)
    df = pd.read_csv(file)
    df['Line Item'] = df['Line Item'].str.strip()
    return df, df.columns[1]

bs_df, bs_col = load_csv('*BS*.csv')
cf_df, cf_col = load_csv('*CF*.csv')
pl_df, _ = load_csv('*PL*.csv')

# Find 9 months 2025 column in PL file
pl_9m_col = None
for col in pl_df.columns:
    col_str = str(col).lower()
    if '9 months' in col_str and '2025' in col_str:
        pl_9m_col = col
        break
if pl_9m_col is None:
    pl_9m_col = pl_df.columns[3]  # Fallback to 4th column (9 months 2025)

operating_cf = find_value(cf_df, 'Net cash provided by operating activities', cf_col)
revenue = find_value(pl_df, 'Total revenues', pl_9m_col)
capex = abs(find_value(cf_df, 'Purchases of property and equipment excluding finance leases', cf_col))
current_liabilities = find_value(bs_df, 'Total current liabilities', bs_col)

ocf_margin = round((operating_cf / revenue) * 100, 3)
capex_ratio = round(capex / operating_cf, 3)
coverage_ratio = round(operating_cf / current_liabilities, 3)

out.write_text(f'{ocf_margin}\n{capex_ratio}\n{coverage_ratio}')
PYTHON_EOF

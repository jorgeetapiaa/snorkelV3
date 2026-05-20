#!/usr/bin/env bash
set -euo pipefail
pip install -q pandas openpyxl

# Create the financial analysis module at the exact path required by instruction.md.
# instruction.md requires /app/financial_metrics.py to exist and to be executable as a
# script that writes /app/results.txt as comma-separated values rounded to 2 decimals.
cat > /app/financial_metrics.py << 'EOF'
"""Caterpillar financial analysis (fiscal year 2024).

Computes, per instruction.md:
  - Return on Assets       = (Net Income / Total Assets) * 100
  - Asset Turnover Ratio   =  Total Revenue / Total Assets
  - Book Value Per Share   =  Total Equity / Shares Outstanding

All metrics use fiscal year 2024 figures (2024 Total Assets only).
Results are written to /app/results.txt as a single comma-separated line,
each value rounded to exactly two decimal places.
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path("/app/data")
RESULTS_PATH = Path("/app/results.txt")


def _load(name: str) -> pd.DataFrame:
    df = pd.read_excel(DATA_DIR / name)
    df.columns = df.columns.str.strip()
    df.set_index(df.columns[0].strip(), inplace=True)
    df.index = df.index.str.strip()
    return df


def get_value(df: pd.DataFrame, row_label: str, col_label: str) -> float:
    """Safely extract a single numeric scalar for a row/column label."""
    matches = df.index[df.index.str.lower().str.strip() == row_label.lower().strip()]
    value = df.loc[matches, col_label]
    if isinstance(value, pd.Series):
        value = value.iloc[0]
    return float(value)


def compute_metrics() -> tuple[float, float, float]:
    bal = _load("Caterpillar Balance Sheet.xlsx")
    inc = _load("Caterpillar Income Statement.xlsx")

    # Fiscal year 2024 figures only.
    ta_2024 = get_value(bal, "Total Assets", "2024")
    ni_2024 = get_value(inc, "Net Income Available to Common Stockholders", "2024")
    tr_2024 = get_value(inc, "Total Revenue", "2024")
    te_2024 = get_value(bal, "Total Equity", "2024")
    waso_2024 = get_value(inc, "Basic Weighted Average Shares Outstanding", "2024")

    # Formulas per instruction.md, fiscal year 2024 (2024 Total Assets only).
    roa = (ni_2024 / ta_2024) * 100
    asset_turnover = tr_2024 / ta_2024
    bvps = te_2024 / waso_2024
    return roa, asset_turnover, bvps


def main() -> None:
    roa, asset_turnover, bvps = compute_metrics()
    RESULTS_PATH.write_text(f"{roa:.2f},{asset_turnover:.2f},{bvps:.2f}\n")


if __name__ == "__main__":
    main()
EOF

# Run the module as a script so it produces /app/results.txt.
cd /app
python3 /app/financial_metrics.py

# Fail loudly if the required output was not produced.
test -f /app/results.txt
cat /app/results.txt

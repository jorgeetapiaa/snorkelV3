#!/bin/bash

set -euo pipefail

cat > /app/cash_flow_metrics.py <<'PYTHON_EOF'
from __future__ import annotations

import csv
import re
from pathlib import Path
from zipfile import ZipFile


DATA_DIR = Path("/app/data")
ARCHIVE_PATH = DATA_DIR / "TSLA_Financials.zip"
RESULT_PATH = Path("/app/results.txt")


def extract_archive() -> None:
    with ZipFile(ARCHIVE_PATH) as archive:
        archive.extractall(DATA_DIR)


def read_rows(filename: str) -> list[dict[str, str]]:
    path = DATA_DIR / filename
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def parse_amount(value: str) -> float:
    text = str(value).strip().replace("$", "").replace(",", "")
    if text in {"", "-", "—"}:
        raise ValueError(f"blank financial value: {value!r}")
    is_negative = text.startswith("(") and text.endswith(")")
    amount = float(re.sub(r"[^0-9.-]", "", text.strip("()")))
    return -amount if is_negative else amount


def period_column(rows: list[dict[str, str]], *hints: str) -> str:
    for column in rows[0]:
        lowered = column.lower()
        if column != "Line Item" and all(hint.lower() in lowered for hint in hints):
            return column
    raise ValueError(f"missing period column for {hints}")


def find_value(rows: list[dict[str, str]], label_pattern: str, column: str) -> float:
    pattern = re.compile(label_pattern, re.IGNORECASE)
    for row in rows:
        if pattern.search(row["Line Item"]):
            return parse_amount(row[column])
    raise ValueError(f"missing line item matching {label_pattern!r}")


def calculate_metrics() -> list[float]:
    extract_archive()

    balance_sheet = read_rows("TSLA_Q3_2025_BS.csv")
    cash_flow = read_rows("TSLA_Q3_2025_CF.csv")
    profit_loss = read_rows("TSLA_Q3_2025_PL.csv")

    bs_col = period_column(balance_sheet, "2025")
    cf_col = period_column(cash_flow, "2025")
    pl_col = period_column(profit_loss, "9 months", "2025")

    operating_cash_flow = find_value(
        cash_flow,
        r"Net cash provided by operating activities",
        cf_col,
    )
    total_revenue = find_value(profit_loss, r"Total revenues", pl_col)
    capex = abs(
        find_value(
            cash_flow,
            r"Purchases of property and equipment excluding finance leases",
            cf_col,
        )
    )

    try:
        debt_service = find_value(cash_flow, r"Total Debt Service", cf_col)
    except ValueError:
        interest_expense = abs(find_value(profit_loss, r"Interest expense", pl_col))
        current_debt = abs(
            find_value(balance_sheet, r"Current portion of debt and finance leases", bs_col)
        )
        debt_service = interest_expense + current_debt

    return [
        round((operating_cash_flow / total_revenue) * 100, 3),
        round(capex / operating_cash_flow, 3),
        round(operating_cash_flow / debt_service, 3),
    ]


def main() -> None:
    metrics = calculate_metrics()
    RESULT_PATH.write_text("\n".join(f"{metric:.3f}" for metric in metrics) + "\n")


if __name__ == "__main__":
    main()
PYTHON_EOF

python3 /app/cash_flow_metrics.py

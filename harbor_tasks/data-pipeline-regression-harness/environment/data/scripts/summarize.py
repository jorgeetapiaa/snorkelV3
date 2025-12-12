#!/usr/bin/env python3
"""Sales summarization script.

Reads sales events and produces daily summaries.
"""

import json
import pandas as pd
from datetime import datetime


def main():
    # Read JSONL input
    records = []
    with open("/app/input/sales.jsonl", "r") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    
    df = pd.DataFrame(records)
    
    # Parse timestamps and extract date
    df["date"] = pd.to_datetime(df["timestamp"]).dt.date.astype(str)
    
    # Calculate totals
    df["total_amount"] = df["quantity"] * df["unit_price"]
    
    # Group by date
    summary = df.groupby("date").agg({
        "quantity": "sum",
        "total_amount": "sum",
        "product_id": "nunique",
        "customer_id": "nunique"
    }).reset_index()
    
    # Rename columns
    summary.columns = ["date", "total_quantity", "total_revenue", "unique_products", "unique_customers"]
    
    # Add run_id (this will be ignored in comparison)
    summary["run_id"] = "run_" + datetime.now().strftime("%Y%m%d%H%M%S")
    
    # Calculate average order value
    summary["avg_order_value"] = summary["total_revenue"] / summary["total_quantity"]
    
    # Write output
    summary.to_csv("/app/out/sales_summary.csv", index=False)


if __name__ == "__main__":
    main()

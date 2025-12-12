#!/usr/bin/env python3
"""Product metrics calculation script.

Reads product data and calculates various metrics.
"""

import json
import pandas as pd


def main():
    # Read JSONL input
    records = []
    with open("/app/input/products.jsonl", "r") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    
    df = pd.DataFrame(records)
    
    # Calculate price per kg
    df["price_per_kg"] = df["base_price"] / df["weight_kg"]
    
    # Create category rank (deterministic by sorting by id within category)
    df = df.sort_values(["category", "id"])
    df["category_rank"] = df.groupby("category").cumcount() + 1
    
    # Calculate normalized price (within category)
    category_max = df.groupby("category")["base_price"].transform("max")
    df["normalized_price"] = df["base_price"] / category_max
    
    # Select columns for output
    result = df[["id", "sku", "name", "category", "base_price", "price_per_kg", "category_rank", "normalized_price"]]
    
    # Write as parquet
    result.to_parquet("/app/out/product_metrics.parquet", index=False)


if __name__ == "__main__":
    main()

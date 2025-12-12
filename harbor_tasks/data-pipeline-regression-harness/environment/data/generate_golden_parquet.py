#!/usr/bin/env python3
"""Generate the golden parquet file for product metrics.

This script creates the expected output for the product_metrics task.
"""

import pandas as pd
import hashlib


def hash_value(value: str, prefix: str) -> str:
    """Hash a value with a prefix."""
    hash_digest = hashlib.md5(str(value).encode()).hexdigest()[:8]
    return f"{prefix}{hash_digest}"


def main():
    # Create the expected product metrics data
    # This matches what /app/scripts/metrics.py produces
    # Sorted by category (alphabetic), then by id within category
    data = [
        # accessories (P004, P008)
        {"id": "P004", "sku": "ACCSRY-004", "name": "Basic Accessory", "category": "accessories", "base_price": 9.99, "price_per_kg": 99.9, "category_rank": 1, "normalized_price": 0.49974987493746873},
        {"id": "P008", "sku": "ACCSRY-008", "name": "Premium Accessory", "category": "accessories", "base_price": 19.99, "price_per_kg": 99.95, "category_rank": 2, "normalized_price": 1.0},
        # devices (P003, P007)
        {"id": "P003", "sku": "DEVICE-003", "name": "Smart Device", "category": "devices", "base_price": 199.00, "price_per_kg": 165.83333333333334, "category_rank": 1, "normalized_price": 1.0},
        {"id": "P007", "sku": "DEVICE-007", "name": "Basic Device", "category": "devices", "base_price": 99.00, "price_per_kg": 110.0, "category_rank": 2, "normalized_price": 0.4974874371859296},
        # gadgets (P002, P006)
        {"id": "P002", "sku": "GADGET-002", "name": "Premium Gadget", "category": "gadgets", "base_price": 49.50, "price_per_kg": 61.875, "category_rank": 1, "normalized_price": 1.0},
        {"id": "P006", "sku": "GADGET-006", "name": "Economy Gadget", "category": "gadgets", "base_price": 24.50, "price_per_kg": 40.833333333333336, "category_rank": 2, "normalized_price": 0.494949494949495},
        # widgets (P001, P005)
        {"id": "P001", "sku": "WIDGET-001", "name": "Standard Widget", "category": "widgets", "base_price": 29.99, "price_per_kg": 59.98, "category_rank": 1, "normalized_price": 0.4999166527754626},
        {"id": "P005", "sku": "WIDGET-005", "name": "Deluxe Widget", "category": "widgets", "base_price": 59.99, "price_per_kg": 85.7, "category_rank": 2, "normalized_price": 1.0},
    ]
    
    df = pd.DataFrame(data)
    
    # Write as parquet
    df.to_parquet("/app/golden/product_metrics.parquet.gold", index=False)
    print("Generated /app/golden/product_metrics.parquet.gold")


if __name__ == "__main__":
    main()

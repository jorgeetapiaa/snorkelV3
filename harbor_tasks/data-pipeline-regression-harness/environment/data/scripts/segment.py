#!/usr/bin/env python3
"""Customer segmentation script.

Reads customer data and segments by annual spend and age groups.
"""

import pandas as pd
from datetime import datetime


def main():
    # Read input
    df = pd.read_csv("/app/input/customers.csv")
    
    # Create spend segments
    def get_spend_segment(spend):
        if spend < 10000:
            return "low"
        elif spend < 15000:
            return "medium"
        elif spend < 20000:
            return "high"
        else:
            return "premium"
    
    # Create age groups
    def get_age_group(age):
        if age < 30:
            return "young"
        elif age < 40:
            return "middle"
        elif age < 50:
            return "senior"
        else:
            return "veteran"
    
    # Apply segmentation
    df["spend_segment"] = df["annual_spend"].apply(get_spend_segment)
    df["age_group"] = df["age"].apply(get_age_group)
    
    # Calculate segment score (deterministic)
    df["segment_score"] = (df["annual_spend"] / 1000) * (df["age"] / 10)
    
    # Add processing timestamp (this will be ignored in comparison)
    df["processing_timestamp"] = datetime.now().isoformat()
    
    # Select and order columns
    result = df[["id", "name", "region", "spend_segment", "age_group", "segment_score", "processing_timestamp"]]
    
    # Write output
    result.to_csv("/app/out/customers_segments.csv", index=False)


if __name__ == "__main__":
    main()

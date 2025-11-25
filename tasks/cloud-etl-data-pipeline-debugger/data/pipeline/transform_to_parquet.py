#!/usr/bin/env python3
"""
Transform CSV data to Parquet format.
Simulates an AWS Glue/Azure Data Factory/GCP Dataflow job.
"""
import pandas as pd
import sys
from pathlib import Path

def main():
    input_path = Path("/data/sample.csv")
    output_path = Path("/data/output/data.parquet")
    
    print(f"[TRANSFORM] Reading CSV from {input_path}")
    
    if not input_path.exists():
        print(f"[TRANSFORM] ERROR: Input file {input_path} not found!", file=sys.stderr)
        sys.exit(1)
    
    # Read CSV data
    df = pd.read_csv(input_path)
    print(f"[TRANSFORM] Loaded {len(df)} rows")
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write to Parquet
    df.to_parquet(output_path, engine='fastparquet', compression='snappy')
    print(f"[TRANSFORM] Successfully wrote Parquet to {output_path}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

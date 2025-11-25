#!/usr/bin/env python3
"""
Query Parquet data and write results.
Simulates an AWS Athena query.
"""
import pandas as pd
import sys
from pathlib import Path

def main():
    input_path = Path("/data/output/data.parquet")
    output_path = Path("/data/query_result.txt")
    
    print(f"[QUERY] Reading Parquet from {input_path}")
    
    if not input_path.exists():
        print(f"[QUERY] ERROR: Input file {input_path} not found!", file=sys.stderr)
        print("[QUERY] The transformation step may not have completed yet.", file=sys.stderr)
        sys.exit(1)
    
    # Read Parquet data
    df = pd.read_parquet(input_path, engine='fastparquet')
    print(f"[QUERY] Loaded {len(df)} rows")
    
    # Perform aggregation (simulating an Athena query)
    if 'value' in df.columns:
        total = df['value'].sum()
        result = f"sum,value_total={total}"
        print(f"[QUERY] Query result: {result}")
    else:
        print("[QUERY] ERROR: 'value' column not found in data!", file=sys.stderr)
        sys.exit(1)
    
    # Write result
    with open(output_path, 'w') as f:
        f.write(result + '\n')
    
    print(f"[QUERY] Successfully wrote result to {output_path}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

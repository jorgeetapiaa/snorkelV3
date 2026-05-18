#!/bin/bash

set -e

# Install dependencies
pip install --no-cache-dir pandas==2.2.0 numpy==1.26.4

# Create the outlier detection script
cat > /app/detect_outliers.py << 'PYEOF'

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def detect_outliers_iqr(series: pd.Series, window: int = 100) -> pd.Series:
    """Detect outliers using rolling-window IQR method.
    Returns boolean series where True indicates outlier."""
    # Use pandas rolling window for efficient calculation
    rolling_q1 = series.rolling(window=window, min_periods=4).quantile(0.25)
    rolling_q3 = series.rolling(window=window, min_periods=4).quantile(0.75)
    rolling_iqr = rolling_q3 - rolling_q1
    
    # Calculate bounds
    lower_bound = rolling_q1 - 1.5 * rolling_iqr
    upper_bound = rolling_q3 + 1.5 * rolling_iqr
    
    # Identify outliers
    outliers = (series < lower_bound) | (series > upper_bound)
    outliers = outliers.fillna(False)
    
    return outliers


def detect_outliers_zscore(series: pd.Series, window: int = 100, threshold: float = 3.0) -> tuple:
    """Detect outliers using rolling-window Z-score method.
    Returns (outliers boolean series, z_scores series)."""
    # Use pandas rolling window for efficient calculation
    rolling_mean = series.rolling(window=window, min_periods=2).mean()
    rolling_std = series.rolling(window=window, min_periods=2).std()
    
    # Calculate z-scores
    z_scores = abs((series - rolling_mean) / rolling_std)
    z_scores = z_scores.fillna(0.0)
    
    # Identify outliers
    outliers = z_scores > threshold
    outliers = outliers.fillna(False)
    
    return outliers, z_scores


def detect_date_anomalies(df: pd.DataFrame, date_col: str) -> Dict[int, Dict[str, Any]]:
    """Detect date anomalies: future timestamps and negative intervals.
    Returns dict mapping row index to anomaly info."""
    anomalies = {}
    
    if date_col not in df.columns:
        return anomalies
    
    # Try to parse dates. Normalize mixed tz-aware / tz-naive timestamps by
    # parsing as UTC then dropping the tz so all comparisons are consistent.
    try:
        dates = pd.to_datetime(df[date_col], errors='coerce', utc=True)
        dates = dates.dt.tz_localize(None)
    except Exception:
        try:
            dates = pd.to_datetime(df[date_col], errors='coerce')
            if getattr(dates.dtype, 'tz', None) is not None:
                dates = dates.dt.tz_localize(None)
        except Exception:
            return anomalies

    # Detect future timestamps: any timestamp after the current processing time.
    now = pd.Timestamp.now()
    for idx, date_val in dates.items():
        if pd.notna(date_val) and date_val > now:
            anomalies[idx] = {"type": "future_timestamp", "timestamp": str(date_val)}

    # Detect negative intervals
    time_diffs = dates.diff()
    for idx, diff in time_diffs.items():
        if pd.notna(diff) and diff.total_seconds() < 0:
            if idx not in anomalies:
                anomalies[idx] = {"type": "negative_interval", "timestamp": str(dates.iloc[idx])}
            elif anomalies[idx]["type"] == "future_timestamp":
                # Multiple anomalies
                anomalies[idx]["type"] = "future_timestamp,negative_interval"
    
    return anomalies


def process_transactions(input_path: str, output_csv: str, output_json: str):
    """Process transactions CSV and detect outliers."""
    # Read CSV
    try:
        df = pd.read_csv(input_path, encoding='utf-8')
    except FileNotFoundError:
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading CSV: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Validate required columns
    required_cols = ['amount', 'balance']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        print(f"Error: Missing required columns: {', '.join(missing_cols)}", file=sys.stderr)
        sys.exit(1)
    
    # Find date column
    date_col = None
    for col in ['timestamp', 'date', 'time', 'datetime']:
        if col in df.columns:
            date_col = col
            break
    
    # Convert numeric columns
    df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
    df['balance'] = pd.to_numeric(df['balance'], errors='coerce')
    
    # Detect outliers using IQR method (can be changed to Z-score)
    window_size = 100
    
    # Use IQR for amount
    amount_outliers_iqr = detect_outliers_iqr(df['amount'], window=window_size)
    
    # Calculate IQR metrics for amount (for reporting)
    rolling_q1_amount = df['amount'].rolling(window=window_size, min_periods=4).quantile(0.25)
    rolling_q3_amount = df['amount'].rolling(window=window_size, min_periods=4).quantile(0.75)
    rolling_iqr_amount = rolling_q3_amount - rolling_q1_amount
    amount_lower_bound = rolling_q1_amount - 1.5 * rolling_iqr_amount
    amount_upper_bound = rolling_q3_amount + 1.5 * rolling_iqr_amount
    
    # Use Z-score for balance (to demonstrate both methods)
    balance_outliers_zscore, balance_z_scores = detect_outliers_zscore(df['balance'], window=window_size)
    
    # Detect date anomalies
    date_anomalies = {}
    if date_col:
        date_anomalies = detect_date_anomalies(df, date_col)
    
    # Collect all outlier information
    outliers_list = []
    outlier_row_indices = set()
    outlier_positions = set()
    
    # Use positional index for iteration to ensure correct mapping
    for pos_idx in range(len(df)):
        row_num = pos_idx + 2  # 1-indexed, header is row 1
        df_idx = df.index[pos_idx]  # Get actual DataFrame index value
        
        amount_outlier = amount_outliers_iqr.iloc[pos_idx]
        balance_outlier = balance_outliers_zscore.iloc[pos_idx]
        date_anomaly = df_idx in date_anomalies
        
        if amount_outlier or balance_outlier or date_anomaly:
            outlier_row_indices.add(df_idx)
            outlier_positions.add(pos_idx)
            
            # Calculate IQR metric for amount (distance from bounds)
            amount_metric = None
            if amount_outlier:
                value = df['amount'].iloc[pos_idx]
                if pd.notna(value):
                    lower = amount_lower_bound.iloc[pos_idx]
                    upper = amount_upper_bound.iloc[pos_idx]
                    if pd.notna(lower) and pd.notna(upper):
                        if value < lower:
                            amount_metric = abs(value - lower)
                        else:
                            amount_metric = abs(value - upper)
            
            # Get Z-score metric for balance
            balance_metric = balance_z_scores.iloc[pos_idx] if balance_outlier else None
            
            outlier_info = {
                "row_number": int(row_num),
                "anomaly_types": [],
                "amount_outlier": {
                    "detected": bool(amount_outlier),
                    "method": "iqr" if amount_outlier else None,
                    "value": float(df['amount'].iloc[pos_idx]) if amount_outlier and pd.notna(df['amount'].iloc[pos_idx]) else None,
                    "metric": float(amount_metric) if amount_metric is not None else None
                },
                "balance_outlier": {
                    "detected": bool(balance_outlier),
                    "method": "z_score" if balance_outlier else None,
                    "value": float(df['balance'].iloc[pos_idx]) if balance_outlier and pd.notna(df['balance'].iloc[pos_idx]) else None,
                    "metric": float(balance_metric) if balance_metric is not None else None
                },
                "date_anomaly": {
                    "detected": date_anomaly,
                    "type": date_anomalies[df_idx]["type"] if date_anomaly else None,
                    "timestamp": date_anomalies[df_idx]["timestamp"] if date_anomaly else None
                }
            }
            
            # Build anomaly_types list
            if amount_outlier:
                outlier_info["anomaly_types"].append("amount_outlier")
            if balance_outlier:
                outlier_info["anomaly_types"].append("balance_outlier")
            if date_anomaly:
                if "future_timestamp" in date_anomalies[df_idx]["type"]:
                    outlier_info["anomaly_types"].append("future_timestamp")
                if "negative_interval" in date_anomalies[df_idx]["type"]:
                    outlier_info["anomaly_types"].append("negative_interval")
            
            outliers_list.append(outlier_info)
    
    # Write cleaned CSV by filtering the RAW input lines (not round-tripping
    # through pandas) so that the exact original formatting (quoting style,
    # whitespace, delimiters, field formatting) of every non-outlier row is
    # preserved byte-for-byte, and original row order is maintained.
    output_dir = Path(output_csv).parent
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(input_path, 'r', encoding='utf-8', newline='') as f:
        raw_content = f.read()
    trailing_newline = raw_content.endswith('\n')
    raw_lines = raw_content.split('\n')
    if trailing_newline and raw_lines and raw_lines[-1] == '':
        raw_lines = raw_lines[:-1]
    header_line = raw_lines[0] if raw_lines else ''
    data_lines = raw_lines[1:]
    kept = [header_line]
    for line_pos, line in enumerate(data_lines):
        if line_pos not in outlier_positions:
            kept.append(line)
    with open(output_csv, 'w', encoding='utf-8', newline='') as f:
        f.write('\n'.join(kept))
        if trailing_newline:
            f.write('\n')
    
    # Generate summary
    summary = {
        "amount_outliers": int(amount_outliers_iqr.sum()),
        "balance_outliers": int(balance_outliers_zscore.sum()),
        "date_anomalies": len(date_anomalies)
    }
    
    # Create report
    report = {
        "total_outliers": len(outliers_list),
        "outliers": outliers_list,
        "summary": summary
    }
    
    # Write report JSON
    output_dir = Path(output_json).parent
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"Outlier detection complete. Found {len(outliers_list)} outliers.")


def main():
    input_path = "/data/transactions.csv"
    output_csv = "/output/cleaned_transactions.csv"
    output_json = "/output/outliers_report.json"
    
    # Check if input file exists
    if not Path(input_path).exists():
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)
    
    process_transactions(input_path, output_csv, output_json)


if __name__ == '__main__':
    main()
PYEOF

chmod +x /app/detect_outliers.py

echo "Outlier detection script created successfully"


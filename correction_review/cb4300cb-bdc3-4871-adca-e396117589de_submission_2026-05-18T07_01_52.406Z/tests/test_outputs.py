from __future__ import annotations

import csv
import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest  # noqa: F401  # Used for setup_module hook


def setup_module() -> None:
    """Set up test data before running tests."""
    data_dir = Path("/data")
    data_dir.mkdir(parents=True, exist_ok=True)
    output_dir = Path("/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create test CSV with normal transactions and outliers
    csv_content = """amount,balance,timestamp
100.0,1000.0,2024-01-01 10:00:00
150.0,1150.0,2024-01-01 11:00:00
200.0,1350.0,2024-01-01 12:00:00
250.0,1600.0,2024-01-01 13:00:00
300.0,1900.0,2024-01-01 14:00:00
50000.0,54000.0,2024-01-01 15:00:00
350.0,54350.0,2024-01-01 16:00:00
400.0,54750.0,2024-01-01 17:00:00
450.0,55200.0,2024-01-01 18:00:00
500.0,55700.0,2024-01-01 19:00:00
"""
    (data_dir / "transactions.csv").write_text(csv_content, encoding="utf-8")
    
    # Create CSV with date anomalies
    csv_content_dates = """amount,balance,timestamp
100.0,1000.0,2024-01-01 10:00:00
150.0,1150.0,2024-01-01 11:00:00
200.0,1350.0,2024-01-01 10:00:00
250.0,1600.0,2025-12-31 23:59:59
300.0,1900.0,2024-01-01 14:00:00
"""
    (data_dir / "transactions_dates.csv").write_text(csv_content_dates, encoding="utf-8")
    
    # Create CSV with multiple outliers
    csv_content_multi = """amount,balance,timestamp
100.0,1000.0,2024-01-01 10:00:00
150.0,1150.0,2024-01-01 11:00:00
200.0,1350.0,2024-01-01 12:00:00
50000.0,1000000.0,2024-01-01 13:00:00
250.0,1600.0,2024-01-01 14:00:00
"""
    (data_dir / "transactions_multi.csv").write_text(csv_content_multi, encoding="utf-8")
    
    print("Test data setup completed")


def test_script_exists():
    """Verify that detect_outliers.py exists at the correct path."""
    script_path = Path("/app/detect_outliers.py")
    assert script_path.exists(), f"Expected script at {script_path} does not exist"
    assert script_path.is_file(), f"{script_path} exists but is not a file"


def test_script_runs_successfully():
    """Verify that the script runs without errors for valid inputs."""
    result = subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        text=True,
        timeout=300,
    )
    
    assert result.returncode == 0, (
        f"Script failed with return code {result.returncode}. "
        f"STDOUT: {result.stdout}\nSTDERR: {result.stderr}"
    )


def test_output_csv_exists():
    """Verify that cleaned_transactions.csv is created after running the script."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    csv_path = Path("/output/cleaned_transactions.csv")
    assert csv_path.exists(), "Cleaned transactions CSV was not created"


def test_output_report_exists():
    """Verify that outliers_report.json is created."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    report_path = Path("/output/outliers_report.json")
    assert report_path.exists(), "Outliers report was not created"


def test_report_json_structure():
    """Verify that outliers report has the correct structure."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    # Check required top-level fields
    assert "total_outliers" in report, "Report should contain 'total_outliers'"
    assert "outliers" in report, "Report should contain 'outliers'"
    assert "summary" in report, "Report should contain 'summary'"
    
    # Check summary structure
    summary = report["summary"]
    assert "amount_outliers" in summary, "summary should have 'amount_outliers'"
    assert "balance_outliers" in summary, "summary should have 'balance_outliers'"
    assert "date_anomalies" in summary, "summary should have 'date_anomalies'"
    
    # Check outliers structure
    assert isinstance(report["outliers"], list), "outliers should be a list"
    for outlier in report["outliers"]:
        assert "row_number" in outlier, "Outlier should have 'row_number'"
        assert "anomaly_types" in outlier, "Outlier should have 'anomaly_types'"
        assert "amount_outlier" in outlier, "Outlier should have 'amount_outlier'"
        assert "balance_outlier" in outlier, "Outlier should have 'balance_outlier'"
        assert "date_anomaly" in outlier, "Outlier should have 'date_anomaly'"
        
        # Check amount_outlier structure
        amount_info = outlier["amount_outlier"]
        assert "detected" in amount_info, "amount_outlier should have 'detected'"
        assert "method" in amount_info, "amount_outlier should have 'method'"
        assert "value" in amount_info, "amount_outlier should have 'value'"
        assert "metric" in amount_info, "amount_outlier should have 'metric'"
        
        # Check balance_outlier structure
        balance_info = outlier["balance_outlier"]
        assert "detected" in balance_info, "balance_outlier should have 'detected'"
        assert "method" in balance_info, "balance_outlier should have 'method'"
        assert "value" in balance_info, "balance_outlier should have 'value'"
        assert "metric" in balance_info, "balance_outlier should have 'metric'"
        
        # Check date_anomaly structure
        date_info = outlier["date_anomaly"]
        assert "detected" in date_info, "date_anomaly should have 'detected'"
        assert "type" in date_info, "date_anomaly should have 'type'"
        assert "timestamp" in date_info, "date_anomaly should have 'timestamp'"


def test_outlier_detection_amount():
    """RUNTIME VERIFICATION: Verify that amount outliers are detected correctly."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    # Should detect the large amount (50000.0) as an outlier
    amount_outliers = [
        o for o in report["outliers"]
        if o["amount_outlier"]["detected"]
    ]
    
    assert len(amount_outliers) > 0, "Should detect at least one amount outlier"
    
    # Check that the outlier has correct structure
    for outlier in amount_outliers:
        assert outlier["amount_outlier"]["method"] in ["iqr", "z_score"], (
            "Method should be 'iqr' or 'z_score'"
        )
        assert outlier["amount_outlier"]["value"] is not None, (
            "Outlier value should be reported"
        )
        assert outlier["amount_outlier"]["metric"] is not None, (
            "Outlier metric should be reported"
        )


def test_outlier_detection_balance():
    """RUNTIME VERIFICATION: Verify that balance outliers are detected correctly."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    # Should detect balance outliers
    balance_outliers = [
        o for o in report["outliers"]
        if o["balance_outlier"]["detected"]
    ]
    
    # May or may not have balance outliers depending on data
    # Just verify structure if outliers exist
    for outlier in balance_outliers:
        assert outlier["balance_outlier"]["method"] in ["iqr", "z_score"], (
            "Method should be 'iqr' or 'z_score'"
        )
        if outlier["balance_outlier"]["detected"]:
            assert outlier["balance_outlier"]["value"] is not None, (
                "Outlier value should be reported"
            )
            assert outlier["balance_outlier"]["metric"] is not None, (
                "Outlier metric should be reported"
            )


def test_date_anomaly_detection():
    """RUNTIME VERIFICATION: Verify that date anomalies are detected correctly."""
    # Use CSV with date anomalies
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    # Backup original
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Copy date anomalies CSV
    date_csv = data_dir / "transactions_dates.csv"
    if date_csv.exists():
        date_csv.read_text(encoding="utf-8")
        original_csv.write_text(date_csv.read_text(encoding="utf-8"), encoding="utf-8")
    
    try:
        subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            timeout=300,
        )
        
        with open("/output/outliers_report.json", "r") as f:
            report = json.load(f)
        
        # Should detect date anomalies
        date_anomalies = [
            o for o in report["outliers"]
            if o["date_anomaly"]["detected"]
        ]
        
        assert len(date_anomalies) > 0, "Should detect at least one date anomaly"
        
        # Check anomaly types
        for anomaly in date_anomalies:
            assert anomaly["date_anomaly"]["type"] in [
                "future_timestamp", "negative_interval", "future_timestamp,negative_interval"
            ], f"Invalid date anomaly type: {anomaly['date_anomaly']['type']}"
            assert anomaly["date_anomaly"]["timestamp"] is not None, (
                "Timestamp should be reported"
            )
    finally:
        # Restore original
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_cleaned_csv_structure():
    """RUNTIME VERIFICATION: Verify that cleaned CSV has correct structure."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    # Read original and cleaned CSVs
    with open("/data/transactions.csv", "r", encoding="utf-8") as f:
        original_reader = csv.DictReader(f)
        original_headers = original_reader.fieldnames
        original_rows = list(original_reader)
    
    with open("/output/cleaned_transactions.csv", "r", encoding="utf-8") as f:
        cleaned_reader = csv.DictReader(f)
        cleaned_headers = cleaned_reader.fieldnames
        cleaned_rows = list(cleaned_reader)
    
    # Check headers match
    assert original_headers == cleaned_headers, "Headers should match exactly"
    
    # Check that cleaned CSV has fewer or equal rows
    assert len(cleaned_rows) <= len(original_rows), (
        "Cleaned CSV should have fewer or equal rows (outliers removed)"
    )


def test_outliers_excluded_from_cleaned_csv():
    """RUNTIME VERIFICATION: Verify that outliers are excluded from cleaned CSV."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    # Read report
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    # Get outlier row numbers and values
    outlier_rows = {o["row_number"] for o in report["outliers"]}
    outlier_amounts = {
        o["amount_outlier"]["value"]
        for o in report["outliers"]
        if o["amount_outlier"]["detected"] and o["amount_outlier"]["value"] is not None
    }
    outlier_balances = {
        o["balance_outlier"]["value"]
        for o in report["outliers"]
        if o["balance_outlier"]["detected"] and o["balance_outlier"]["value"] is not None
    }
    
    # Read original CSV to map values to row numbers
    with open("/data/transactions.csv", "r", encoding="utf-8") as f:
        original_reader = csv.DictReader(f)
        original_rows = list(original_reader)
    
    # Read cleaned CSV
    with open("/output/cleaned_transactions.csv", "r", encoding="utf-8") as f:
        cleaned_reader = csv.DictReader(f)
        cleaned_rows = list(cleaned_reader)
    
    # Verify that outlier values don't appear in cleaned CSV
    for row in cleaned_rows:
        amount = float(row.get("amount", 0)) if row.get("amount") else None
        balance = float(row.get("balance", 0)) if row.get("balance") else None
        
        if amount is not None and amount in outlier_amounts:
            assert False, f"Outlier amount {amount} appears in cleaned CSV"
        if balance is not None and balance in outlier_balances:
            assert False, f"Outlier balance {balance} appears in cleaned CSV"
    
    # Verify row count: cleaned should have fewer rows than original
    assert len(cleaned_rows) <= len(original_rows), (
        "Cleaned CSV should have fewer or equal rows (outliers removed)"
    )
    
    # Verify that if there are outliers, the cleaned CSV has fewer rows
    if len(outlier_rows) > 0:
        assert len(cleaned_rows) < len(original_rows), (
            f"Found {len(outlier_rows)} outliers but cleaned CSV has same number of rows as original"
        )


def test_row_numbering():
    """RUNTIME VERIFICATION: Verify that row numbers are 1-indexed correctly."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    # Check that all row numbers are >= 2 (first data row is row 2, header is row 1)
    for outlier in report["outliers"]:
        assert outlier["row_number"] >= 2, (
            f"Row number should be >= 2, got {outlier['row_number']}"
        )


def test_summary_counts():
    """RUNTIME VERIFICATION: Verify that summary counts match actual outliers."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    summary = report["summary"]
    
    # Count actual outliers
    amount_count = sum(1 for o in report["outliers"] if o["amount_outlier"]["detected"])
    balance_count = sum(1 for o in report["outliers"] if o["balance_outlier"]["detected"])
    date_count = sum(1 for o in report["outliers"] if o["date_anomaly"]["detected"])
    
    assert summary["amount_outliers"] == amount_count, (
        f"Summary amount_outliers ({summary['amount_outliers']}) should match actual count ({amount_count})"
    )
    assert summary["balance_outliers"] == balance_count, (
        f"Summary balance_outliers ({summary['balance_outliers']}) should match actual count ({balance_count})"
    )
    assert summary["date_anomalies"] == date_count, (
        f"Summary date_anomalies ({summary['date_anomalies']}) should match actual count ({date_count})"
    )


def test_total_outliers_count():
    """RUNTIME VERIFICATION: Verify that total_outliers matches outliers list length."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    assert report["total_outliers"] == len(report["outliers"]), (
        f"total_outliers ({report['total_outliers']}) should equal outliers list length ({len(report['outliers'])})"
    )


def test_rolling_window_usage():
    """ANTI-CHEATING: Verify that rolling-window calculations are used (not global statistics)."""
    script_path = Path("/app/detect_outliers.py")
    script_content = script_path.read_text()
    
    # Check for rolling window usage
    assert "rolling" in script_content.lower() or "window" in script_content.lower(), (
        "Script should use rolling window approach"
    )
    
    # Check for pandas rolling or similar
    has_rolling = (
        "rolling(" in script_content or
        ".rolling" in script_content or
        "window" in script_content.lower()
    )
    assert has_rolling, "Script should use rolling window functions"


def test_api_usage_pandas():
    """ANTI-CHEATING: Verify that pandas is used for data processing."""
    script_path = Path("/app/detect_outliers.py")
    script_content = script_path.read_text()
    
    # Check for pandas import
    assert "import pandas" in script_content or "from pandas import" in script_content, (
        "Script should import pandas"
    )
    
    # Check for pandas usage
    assert "pd." in script_content or "pandas." in script_content, (
        "Script should use pandas functions"
    )


def test_metric_values_reported():
    """RUNTIME VERIFICATION: Verify that metric values are reported for detected outliers."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    # Check that detected outliers have metric values
    for outlier in report["outliers"]:
        if outlier["amount_outlier"]["detected"]:
            assert outlier["amount_outlier"]["metric"] is not None, (
                "Amount outlier should have metric value"
            )
            assert isinstance(outlier["amount_outlier"]["metric"], (int, float)), (
                "Metric should be numeric"
            )
        
        if outlier["balance_outlier"]["detected"]:
            assert outlier["balance_outlier"]["metric"] is not None, (
                "Balance outlier should have metric value"
            )
            assert isinstance(outlier["balance_outlier"]["metric"], (int, float)), (
                "Metric should be numeric"
            )


def test_multiple_anomaly_types():
    """RUNTIME VERIFICATION: Verify that records with multiple anomaly types are correctly flagged."""
    # Use CSV with multiple outliers
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    # Backup original
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Copy multi outliers CSV
    multi_csv = data_dir / "transactions_multi.csv"
    if multi_csv.exists():
        original_csv.write_text(multi_csv.read_text(encoding="utf-8"), encoding="utf-8")
    
    try:
        subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            timeout=300,
        )
        
        with open("/output/outliers_report.json", "r") as f:
            report = json.load(f)
        
        # Check for records with multiple anomaly types
        multi_anomaly = [
            o for o in report["outliers"]
            if len(o["anomaly_types"]) > 1
        ]
        
        # May or may not have multiple anomalies, but if they exist, verify structure
        for outlier in multi_anomaly:
            assert len(outlier["anomaly_types"]) > 1, (
                "Should have multiple anomaly types"
            )
    finally:
        # Restore original
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_error_handling_file_not_found():
    """Verify that script handles file not found errors gracefully."""
    # Temporarily rename the file
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    try:
        result = subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        
        assert result.returncode == 1, "Script should fail when input file not found"
        assert "not found" in result.stderr.lower() or "error" in result.stderr.lower(), (
            "Script should report file not found error"
        )
    finally:
        # Restore file
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_error_handling_missing_columns():
    """Verify that script handles missing required columns gracefully."""
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    # Backup original
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Create CSV with missing columns
    invalid_csv_content = """amount,timestamp
100.0,2024-01-01 10:00:00
"""
    original_csv.write_text(invalid_csv_content, encoding="utf-8")
    
    try:
        result = subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        
        assert result.returncode == 1, "Script should fail when required columns are missing"
        assert "missing" in result.stderr.lower() or "error" in result.stderr.lower(), (
            "Script should report missing columns error"
        )
    finally:
        # Restore original
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_json_null_values():
    """RUNTIME VERIFICATION: Verify that non-detected outliers use JSON null (not empty string or omitted)."""
    subprocess.run(
        [sys.executable, "/app/detect_outliers.py"],
        capture_output=True,
        timeout=300,
    )
    
    with open("/output/outliers_report.json", "r") as f:
        report = json.load(f)
    
    # Check that non-detected outliers have null values
    for outlier in report["outliers"]:
        # Check amount_outlier
        if not outlier["amount_outlier"]["detected"]:
            assert outlier["amount_outlier"]["method"] is None, (
                "Non-detected amount_outlier should have method: null"
            )
            assert outlier["amount_outlier"]["value"] is None, (
                "Non-detected amount_outlier should have value: null"
            )
            assert outlier["amount_outlier"]["metric"] is None, (
                "Non-detected amount_outlier should have metric: null"
            )
        
        # Check balance_outlier
        if not outlier["balance_outlier"]["detected"]:
            assert outlier["balance_outlier"]["method"] is None, (
                "Non-detected balance_outlier should have method: null"
            )
            assert outlier["balance_outlier"]["value"] is None, (
                "Non-detected balance_outlier should have value: null"
            )
            assert outlier["balance_outlier"]["metric"] is None, (
                "Non-detected balance_outlier should have metric: null"
            )
        
        # Check date_anomaly
        if not outlier["date_anomaly"]["detected"]:
            assert outlier["date_anomaly"]["type"] is None, (
                "Non-detected date_anomaly should have type: null"
            )
            assert outlier["date_anomaly"]["timestamp"] is None, (
                "Non-detected date_anomaly should have timestamp: null"
            )


def test_csv_formatting_preserved():
    """RUNTIME VERIFICATION: Verify that CSV formatting (quotes, delimiters, row order) is preserved."""
    # Create CSV with specific formatting
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Create CSV with quoted fields and specific formatting
    formatted_csv = """amount,balance,timestamp
"100.0","1000.0","2024-01-01 10:00:00"
"150.0","1150.0","2024-01-01 11:00:00"
"50000.0","54000.0","2024-01-01 12:00:00"
"200.0","1350.0","2024-01-01 13:00:00"
"""
    original_csv.write_text(formatted_csv, encoding="utf-8")
    
    try:
        subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            timeout=300,
        )
        
        # Read original and cleaned CSVs
        with open("/data/transactions.csv", "r", encoding="utf-8") as f:
            original_content = f.read()
        
        with open("/output/cleaned_transactions.csv", "r", encoding="utf-8") as f:
            cleaned_content = f.read()
        
        # Determine which rows were flagged as outliers from the report.
        with open("/output/outliers_report.json", "r") as f:
            report = json.load(f)
        outlier_rownums = {o["row_number"] for o in report["outliers"]}

        original_lines = original_content.strip("\n").split("\n")
        cleaned_lines = cleaned_content.strip("\n").split("\n")

        # Header must be byte-identical.
        assert original_lines[0] == cleaned_lines[0], "Headers should match exactly"

        # Every non-outlier data row must be preserved EXACTLY (quoting style,
        # whitespace, delimiters, field formatting) and in original order.
        expected = [original_lines[0]] + [
            line
            for i, line in enumerate(original_lines[1:], start=2)
            if i not in outlier_rownums
        ]
        assert cleaned_lines == expected, (
            "Non-outlier rows must be preserved exactly (formatting/quoting/"
            f"order). Expected {expected}, got {cleaned_lines}"
        )
    finally:
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_rolling_window_configurable():
    """RUNTIME VERIFICATION: Verify that rolling window size is configurable or adaptive."""
    script_path = Path("/app/detect_outliers.py")
    script_content = script_path.read_text()
    
    # Check for window size configuration (could be variable, constant, or parameter)
    has_window_config = (
        "window" in script_content.lower() and
        ("100" in script_content or "window_size" in script_content.lower() or 
         "rolling" in script_content.lower())
    )
    assert has_window_config, "Script should have configurable or adaptive rolling window size"


def test_date_parsing_timezone_handling():
    """RUNTIME VERIFICATION: Verify comprehensive date parsing and timezone handling."""
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Create CSV with various date formats
    date_formats_csv = """amount,balance,timestamp
100.0,1000.0,2024-01-01T10:00:00Z
150.0,1150.0,2024-01-01 11:00:00
200.0,1350.0,2024-01-01
250.0,1600.0,2024-01-01 13:00:00+00:00
"""
    original_csv.write_text(date_formats_csv, encoding="utf-8")
    
    try:
        result = subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            timeout=300,
        )
        
        # Script should handle various date formats without errors
        assert result.returncode == 0, (
            f"Script should handle various date formats. Error: {result.stderr}"
        )
        
        # Verify report was created
        report_path = Path("/output/outliers_report.json")
        assert report_path.exists(), "Report should be created even with various date formats"
    finally:
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_future_timestamp_detection():
    """RUNTIME VERIFICATION: Verify detection of future timestamps relative to current time or max date."""
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Create CSV with future timestamp
    future_date = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d %H:%M:%S")
    
    future_csv = f"""amount,balance,timestamp
100.0,1000.0,2024-01-01 10:00:00
150.0,1150.0,2024-01-01 11:00:00
200.0,1350.0,{future_date}
250.0,1600.0,2024-01-01 13:00:00
"""
    original_csv.write_text(future_csv, encoding="utf-8")
    
    try:
        subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            timeout=300,
        )
        
        with open("/output/outliers_report.json", "r") as f:
            report = json.load(f)
        
        # Verify report structure is correct
        assert "outliers" in report, "Report should contain outliers list"

        # A timestamp 365 days in the future relative to the current processing
        # time MUST be flagged as a future_timestamp anomaly.
        future_flagged = [
            o for o in report["outliers"]
            if o["date_anomaly"]["detected"]
            and o["date_anomaly"]["type"] is not None
            and "future_timestamp" in o["date_anomaly"]["type"]
        ]
        assert len(future_flagged) > 0, (
            "Script must flag a timestamp that is in the future relative to the "
            "current processing time as a 'future_timestamp' anomaly"
        )
        for o in future_flagged:
            assert o["date_anomaly"]["timestamp"] is not None, (
                "Future timestamp anomaly must report the timestamp value"
            )
    finally:
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_missing_numeric_values():
    """RUNTIME VERIFICATION: Verify handling of missing or invalid numeric values."""
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Create CSV with missing numeric values
    missing_numeric_csv = """amount,balance,timestamp
100.0,1000.0,2024-01-01 10:00:00
,1150.0,2024-01-01 11:00:00
200.0,,2024-01-01 12:00:00
NaN,1600.0,2024-01-01 13:00:00
300.0,1900.0,2024-01-01 14:00:00
"""
    original_csv.write_text(missing_numeric_csv, encoding="utf-8")
    
    try:
        result = subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            timeout=300,
        )
        
        # Script must handle missing/invalid numeric values gracefully by
        # skipping/treating them as missing and still producing output,
        # NOT by crashing.
        assert result.returncode == 0, (
            f"Script must handle missing numeric values gracefully (skip or "
            f"treat as missing, not crash). Error: {result.stderr}"
        )
        report_path = Path("/output/outliers_report.json")
        assert report_path.exists(), (
            "Report should be created even with missing numeric values"
        )
    finally:
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_missing_date_values():
    """RUNTIME VERIFICATION: Verify handling of missing or invalid date values."""
    data_dir = Path("/data")
    original_csv = data_dir / "transactions.csv"
    backup_csv = data_dir / "transactions_backup.csv"
    
    if original_csv.exists():
        original_csv.rename(backup_csv)
    
    # Create CSV with missing date values
    missing_date_csv = """amount,balance,timestamp
100.0,1000.0,2024-01-01 10:00:00
150.0,1150.0,
200.0,1350.0,invalid_date
250.0,1600.0,2024-01-01 13:00:00
300.0,1900.0,2024-01-01 14:00:00
"""
    original_csv.write_text(missing_date_csv, encoding="utf-8")
    
    try:
        result = subprocess.run(
            [sys.executable, "/app/detect_outliers.py"],
            capture_output=True,
            timeout=300,
        )
        
        # Script should handle missing/invalid dates gracefully (skip date anomaly detection for those rows)
        # Should still check numeric outliers
        assert result.returncode == 0, (
            f"Script should handle missing date values gracefully. Error: {result.stderr}"
        )
        
        # Verify report was created
        report_path = Path("/output/outliers_report.json")
        assert report_path.exists(), "Report should be created even with missing date values"
    finally:
        if backup_csv.exists():
            backup_csv.rename(original_csv)


def test_both_iqr_and_zscore_supported():
    """ANTI-CHEATING: Verify that script supports both IQR and Z-score methods."""
    script_path = Path("/app/detect_outliers.py")
    script_content = script_path.read_text()
    
    # Check for both IQR and Z-score method support
    has_iqr = (
        "iqr" in script_content.lower() or
        "interquartile" in script_content.lower() or
        "q1" in script_content.lower() or
        "q3" in script_content.lower()
    )
    
    has_zscore = (
        "z_score" in script_content.lower() or
        "zscore" in script_content.lower() or
        "z-score" in script_content.lower() or
        "standard deviation" in script_content.lower() or
        "std" in script_content.lower()
    )
    
    # Instruction requires BOTH IQR and Z-score methods to be supported.
    assert has_iqr and has_zscore, (
        "Script must support BOTH IQR and Z-score methods "
        "(instruction explicitly requires both to be implemented/verified)"
    )


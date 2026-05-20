import pytest
from pathlib import Path

def test_results_file_exists():
    """Verify that results.txt exists"""
    assert Path("/app/results.txt").exists(), "results.txt file not found"

def test_results_format():
    """Ensure results.txt contains three comma-separated numeric values"""
    content = Path("/app/results.txt").read_text().strip()
    parts = content.split(',')
    assert len(parts) == 3, f"Expected 3 comma-separated values, got {len(parts)}"
    for p in parts:
        try:
            float(p)
        except ValueError:
            pytest.fail(f"Invalid numeric value: {p}")

def test_values_rounded_to_two_decimals():
    """Check that all numbers are rounded to exactly two decimals"""
    content = Path("/app/results.txt").read_text().strip()
    for v in content.split(','):
        assert '.' in v, f"Value {v} missing decimal point"
        decimals = v.split('.')[-1]
        assert len(decimals) == 2, f"Value {v} must have exactly 2 decimal places"

def test_expected_values_example():
    """Verify expected Variation 3 outputs"""
    content = Path("/app/results.txt").read_text().strip()
    vals = [float(x) for x in content.split(',')]
    expected = [12.32, 0.74, 40.05]
    assert all(abs(v - e) < 1e-2 for v, e in zip(vals, expected)), \
        f"Expected {expected}, got {vals}"
 
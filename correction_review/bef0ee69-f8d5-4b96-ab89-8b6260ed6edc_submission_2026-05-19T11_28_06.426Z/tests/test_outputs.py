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

def test_financial_metrics_module_exists():
    """instruction.md requires /app/financial_metrics.py to exist as an importable module.

    We verify the file is present and is syntactically valid Python (so an empty or
    junk file is rejected) without executing it, because executing it requires the
    data-analysis libraries the agent installs into its own environment and would
    re-run the analysis as an import side effect.
    """
    module_path = Path("/app/financial_metrics.py")
    assert module_path.exists(), "/app/financial_metrics.py not found"
    source = module_path.read_text()
    assert source.strip(), "/app/financial_metrics.py is empty"
    compile(source, str(module_path), "exec")


def test_expected_values_example():
    """Verify expected fiscal year 2024 outputs.

    instruction.md specifies:
      ROA            = (Net Income / Total Assets) * 100   -> 10792 / 87764 * 100 = 12.30
      Asset Turnover =  Total Revenue / Total Assets       -> 64809 / 87764       =  0.74
      BVPS           =  Total Equity / Shares Outstanding  -> 19494 / 486.7       = 40.05
    All figures are fiscal year 2024 (2024 Total Assets only).
    """
    content = Path("/app/results.txt").read_text().strip()
    vals = [float(x) for x in content.split(',')]
    expected = [12.30, 0.74, 40.05]
    assert all(abs(v - e) < 1e-2 for v, e in zip(vals, expected)), \
        f"Expected {expected}, got {vals}"
 
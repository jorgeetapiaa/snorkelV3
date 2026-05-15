import os
import pytest
from pathlib import Path

def test_result_exists():
    assert Path("/app/results.txt").exists(), "results.txt missing"

def test_result_has_three_lines():
    content = Path("/app/results.txt").read_text().strip()
    lines = [l.strip() for l in content.split('\n') if l.strip()]
    assert len(lines) == 3, f"Expected 3 lines, got {len(lines)}"

def test_result_is_numeric():
    content = Path("/app/results.txt").read_text().strip()
    lines = [l.strip() for l in content.split('\n') if l.strip()]
    for i, line in enumerate(lines, 1):
        try:
            float(line)
        except ValueError:
            pytest.fail(f"Line {i} '{line}' is not a valid number")

def test_expected_values():
    content = Path("/app/results.txt").read_text().strip()
    lines = [float(l.strip()) for l in content.split('\n') if l.strip()]
    assert len(lines) == 3, "Expected exactly 3 values"
    assert round(lines[0], 3) == 15.637, f"Expected Operating Cash Flow Margin 15.637, got {lines[0]}"
    assert round(lines[1], 3) == 0.561, f"Expected Capex Ratio 0.561, got {lines[1]}"
    assert round(lines[2], 3) == 0.349, f"Expected Cash Flow Coverage 0.349, got {lines[2]}"

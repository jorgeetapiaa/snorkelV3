"""Tests for milestone 3: Solver.

This module validates that the implemented solver derives a valid grid
from API-provided regex patterns.
"""

import json
import re
import subprocess
import urllib.error
import urllib.request

from conftest import API_BASE


def test_solver_output_matches_api_patterns():
    """Verify /app/solver.py returns a grid satisfying all row and column regex patterns."""
    result = subprocess.run(
        ["python3", "/app/solver.py"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, (
        "Solver execution failed. "
        f"stdout: {result.stdout} stderr: {result.stderr}"
    )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise AssertionError(f"Solver output is not valid JSON: {result.stdout!r}") from e

    rows = payload.get("rows")
    assert isinstance(rows, list), "Solver output must include a 'rows' list"
    assert len(rows) == 6, "Solver must return exactly 6 rows"
    assert all(isinstance(row, str) and len(row) == 7 for row in rows), (
        "Each returned row must be a 7-character string"
    )

    try:
        with urllib.request.urlopen(f"{API_BASE}/api/board", timeout=5) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, OSError) as e:
        raise AssertionError(f"Failed to reach clues API: {e}") from e

    row_patterns = data["row_patterns"]
    col_patterns = data["col_patterns"]

    for i, (row, pat) in enumerate(zip(rows, row_patterns)):
        assert re.fullmatch(pat, row), (
            f"Row {i+1} '{row}' does not match pattern: {pat}"
        )

    for j, pat in enumerate(col_patterns):
        col = "".join(rows[i][j] for i in range(6))
        assert re.fullmatch(pat, col), (
            f"Column {j+1} '{col}' does not match pattern: {pat}"
        )

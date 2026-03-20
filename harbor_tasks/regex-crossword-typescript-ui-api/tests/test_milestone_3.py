"""Tests for milestone 3: Solver.

The solver is tested implicitly via milestone 4 (solution in UI).
This module validates that the expected solution matches the API patterns.
"""

import json
import re
import urllib.error
import urllib.request

from conftest import API_BASE, EXPECTED_ROWS


def test_expected_solution_matches_api_patterns():
    """Verify the expected solution satisfies all row and column regex patterns."""
    try:
        with urllib.request.urlopen(f"{API_BASE}/api/board", timeout=5) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, OSError) as e:
        raise AssertionError(f"Failed to reach clues API: {e}") from e

    row_patterns = data["row_patterns"]
    col_patterns = data["col_patterns"]

    for i, (row, pat) in enumerate(zip(EXPECTED_ROWS, row_patterns)):
        assert re.fullmatch(pat, row), (
            f"Row {i+1} '{row}' does not match pattern: {pat}"
        )

    for j, pat in enumerate(col_patterns):
        col = "".join(EXPECTED_ROWS[i][j] for i in range(6))
        assert re.fullmatch(pat, col), (
            f"Column {j+1} '{col}' does not match pattern: {pat}"
        )

"""Tests for milestone 3: Solver.

This module validates that the implemented solver derives a valid grid
from API-provided regex patterns.
"""

import json
import re
import subprocess
import urllib.error
import urllib.request

from conftest import API_BASE, BOARD_OVERRIDE_PATH


ALTERNATE_BOARD = {
    "row_patterns": [
        "ABCDEF ",
        "GHIJKL ",
        "MNOPQR ",
        "STUVWX ",
        "YZABCD ",
        "EFGHIJ ",
    ],
    "col_patterns": [
        "AGMSYE",
        "BHNTZF",
        "CIOUAG",
        "DJPVBH",
        "EKQWCI",
        "FLRXDJ",
        "      ",
    ],
    "rows": 6,
    "cols": 7,
}


def _run_solver() -> list[str]:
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
    return rows


def _fetch_board() -> dict:
    try:
        with urllib.request.urlopen(f"{API_BASE}/api/board", timeout=5) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.URLError, OSError) as e:
        raise AssertionError(f"Failed to reach clues API: {e}") from e


def _assert_rows_match_board(rows: list[str], board: dict) -> None:
    row_patterns = board["row_patterns"]
    col_patterns = board["col_patterns"]

    for i, (row, pat) in enumerate(zip(rows, row_patterns)):
        assert re.fullmatch(pat, row), (
            f"Row {i+1} '{row}' does not match pattern: {pat}"
        )

    for j, pat in enumerate(col_patterns):
        col = "".join(rows[i][j] for i in range(6))
        assert re.fullmatch(pat, col), (
            f"Column {j+1} '{col}' does not match pattern: {pat}"
        )


class TestMilestone3:
    """Milestone 3: standalone Python solver correctness."""

    def test_solver_output_matches_api_patterns(self):
        """Verify /app/solver.py returns a grid satisfying all row and column regex patterns."""
        rows = _run_solver()
        _assert_rows_match_board(rows, _fetch_board())

    def test_solver_uses_board_served_over_http(self):
        """Verify /app/solver.py derives its result from the current HTTP /api/board response."""
        BOARD_OVERRIDE_PATH.write_text(json.dumps(ALTERNATE_BOARD), encoding="utf-8")
        try:
            rows = _run_solver()
            _assert_rows_match_board(rows, _fetch_board())
            assert rows == ALTERNATE_BOARD["row_patterns"]
        finally:
            BOARD_OVERRIDE_PATH.unlink(missing_ok=True)

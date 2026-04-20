"""Tests for milestone 4: Solution in UI."""

import json
import subprocess
import urllib.request
from pathlib import Path

from conftest import UI_BASE


def _tests_dir() -> Path:
    return Path("/tests")


def _run_e2e(grep: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["npm", "run", "test:e2e", "--", "--grep", grep],
        cwd=str(_tests_dir()),
        text=True,
        capture_output=True,
        check=False,
    )


def test_api_solve_endpoint_reachable(start_node_server):
    """Verify GET /api/solve returns JSON with exactly six 7-character row strings."""
    with urllib.request.urlopen(f"{UI_BASE}/api/solve", timeout=30) as resp:
        data = json.loads(resp.read().decode())
    rows = data.get("rows")
    assert isinstance(rows, list), "/api/solve must return a 'rows' list"
    assert len(rows) == 6, f"/api/solve must return exactly 6 rows, got {len(rows)}"
    assert all(isinstance(r, str) and len(r) == 7 for r in rows), (
        "Each row from /api/solve must be a 7-character string"
    )


def test_e2e_solution_in_ui(start_node_server):
    """Verify Solve button populates the grid with the correct letters and hyphens for spaces."""
    result = _run_e2e("solve button populates grid with correct solution")
    assert result.returncode == 0, (
        f"E2E solution test failed. stdout: {result.stdout} stderr: {result.stderr}"
    )

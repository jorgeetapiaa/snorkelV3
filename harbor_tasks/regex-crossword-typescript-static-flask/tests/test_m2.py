"""Tests for milestone 2: API Integration."""

import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from conftest import API_BASE, UI_BASE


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


def test_api_board_returns_correct_schema():
    """Verify GET /api/board returns row_patterns, col_patterns, rows, cols."""
    try:
        with urllib.request.urlopen(f"{API_BASE}/api/board", timeout=5) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, OSError) as e:
        raise AssertionError(f"Failed to reach clues API: {e}") from e

    assert "row_patterns" in data
    assert "col_patterns" in data
    assert data.get("rows") == 6
    assert data.get("cols") == 7
    assert len(data["row_patterns"]) == 6
    assert len(data["col_patterns"]) == 7


def test_ui_proxies_api_board():
    """Verify GET /api/board on the UI origin returns the same board schema as the clues API."""
    try:
        with urllib.request.urlopen(f"{UI_BASE}/api/board", timeout=5) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, OSError) as e:
        raise AssertionError(f"Failed to reach UI /api/board: {e}") from e

    assert "row_patterns" in data
    assert "col_patterns" in data
    assert data.get("rows") == 6
    assert data.get("cols") == 7
    assert len(data["row_patterns"]) == 6
    assert len(data["col_patterns"]) == 7


def test_e2e_displays_clues():
    """Verify UI fetches and displays regex pattern clues from the API on page load."""
    result = _run_e2e("displays clues from API")
    assert result.returncode == 0, (
        f"E2E clues test failed. stdout: {result.stdout} stderr: {result.stderr}"
    )



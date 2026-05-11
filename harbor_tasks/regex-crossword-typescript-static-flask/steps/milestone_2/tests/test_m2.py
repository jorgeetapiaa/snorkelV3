"""Tests for milestone 2: API Integration."""

import json
import subprocess
import urllib.error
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


class TestMilestone2:
    """Milestone 2: clues API integration in the UI."""

    def test_ui_proxies_api_board(self, start_node_server):
        """Verify GET /api/board on the UI origin returns the same board schema as the clues API."""
        _ = start_node_server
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

    def test_e2e_displays_clues(self, start_node_server):
        """Verify UI fetches and displays regex pattern clues from the API on page load."""
        _ = start_node_server
        result = _run_e2e("displays clues from API")
        assert result.returncode == 0, (
            f"E2E clues test failed. stdout: {result.stdout} stderr: {result.stderr}"
        )

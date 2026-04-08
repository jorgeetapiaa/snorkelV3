"""Tests for milestone 4: Solution in UI."""

import subprocess
from pathlib import Path

from conftest import SERVER_JS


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


def test_server_exists_for_ui():
    """Verify server.js exists to serve the UI."""
    assert SERVER_JS.exists(), "server.js must exist to serve the crossword UI"


def test_e2e_solution_in_ui():
    """Verify Solve button populates the grid with the correct letters and hyphens for spaces."""
    result = _run_e2e("solve button populates grid with correct solution")
    assert result.returncode == 0, (
        f"E2E solution test failed. stdout: {result.stdout} stderr: {result.stderr}"
    )

"""Tests for milestone 1: Crossword UI."""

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


def test_server_js_exists():
    """Verify server.js exists at /app/server.js."""
    assert SERVER_JS.exists(), f"server.js not found at {SERVER_JS}"


def test_public_index_exists():
    """Verify index.html exists in /app/public/."""
    index_path = Path("/app/public/index.html")
    assert index_path.exists(), f"index.html not found at {index_path}"


def test_e2e_ui_contract():
    """Verify UI renders 6x7 grid with required data-testids."""
    result = _run_e2e("renders crossword UI contract")
    assert result.returncode == 0, (
        f"E2E UI contract test failed. stdout: {result.stdout} stderr: {result.stderr}"
    )

"""Tests for milestone 1: Crossword UI."""

import hashlib
import subprocess
from pathlib import Path

from conftest import CLUES_API, CLUES_API_SHA256, SERVER_JS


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


class TestMilestone1:
    """Milestone 1: initial crossword UI and layout."""

    def test_server_js_exists(self):
        """Verify server.js exists at /app/server.js."""
        assert SERVER_JS.exists(), f"server.js not found at {SERVER_JS}"

    def test_public_index_exists(self):
        """Verify index.html exists in /app/public/."""
        index_path = Path("/app/public/index.html")
        assert index_path.exists(), f"index.html not found at {index_path}"

    def test_public_script_exists(self):
        """Verify at least one JavaScript file exists in /app/public/ for UI logic."""
        public_dir = Path("/app/public")
        assert public_dir.is_dir(), "/app/public directory does not exist"
        js_files = list(public_dir.glob("*.js"))
        assert len(js_files) > 0, "No .js files found in /app/public/"

    def test_clues_api_unmodified(self):
        """Verify /app/clues_api.py has not been modified from its original content."""
        assert CLUES_API.exists(), f"clues_api.py not found at {CLUES_API}"
        digest = hashlib.sha256(CLUES_API.read_bytes()).hexdigest()
        assert digest == CLUES_API_SHA256, (
            f"/app/clues_api.py has been modified (expected sha256 {CLUES_API_SHA256}, got {digest})"
        )

    def test_e2e_ui_contract(self, start_node_server):
        """Verify UI renders 6x7 grid with required data-testids visible on initial page load."""
        _ = start_node_server
        result = _run_e2e("renders crossword UI contract")
        assert result.returncode == 0, (
            f"E2E UI contract test failed. stdout: {result.stdout} stderr: {result.stderr}"
        )

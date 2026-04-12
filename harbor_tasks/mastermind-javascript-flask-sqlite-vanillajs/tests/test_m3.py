"""Tests for milestone 3: vanilla JS UI and static assets."""

import subprocess
from pathlib import Path

import httpx

from conftest import API_BASE, SERVER_FILE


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


class TestMilestone3:
    """Milestone 3: browser UI."""

    def test_server_serves_index(self, server) -> None:
        """GET / returns HTML including required element ids."""
        r = httpx.get(f"{API_BASE}/", timeout=4.0)
        assert r.status_code == 200
        text = r.text
        for eid in (
            "mastermind-app",
            "mastermind-seed",
            "mastermind-new-game",
            "mastermind-guess-input",
            "mastermind-submit-guess",
            "mastermind-feedback",
        ):
            assert eid in text, f"Expected id {eid} in index HTML"

    def test_static_assets(self, server) -> None:
        """Flask serves CSS and JS under /static/."""
        for path in ("/static/css/styles.css", "/static/js/app.js", "/static/js/game-api.js"):
            r = httpx.get(f"{API_BASE}{path}", timeout=4.0)
            assert r.status_code == 200, f"Missing {path}"

    def test_e2e_winning_guess_updates_feedback(self, server) -> None:
        """Playwright: seeded game and correct guess show You won in feedback."""
        assert SERVER_FILE.exists()
        result = _run_e2e("winning guess updates feedback")
        assert result.returncode == 0, (
            f"E2E failed. stdout: {result.stdout} stderr: {result.stderr}"
        )

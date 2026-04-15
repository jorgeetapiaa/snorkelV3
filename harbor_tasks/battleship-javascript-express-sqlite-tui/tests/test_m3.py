"""Tests for milestone 3. Run alone with: pytest tests/test_m3.py"""

import os
import re
import subprocess

import httpx

from conftest import (
    API_BASE,
    SERVER_FILE,
    TUI_FILE,
    _run_tui_demo,
    _wait_for_server,
)


class TestMilestone3:
    """Milestone 3: Node TUI."""

    def test_tui_file_exists(self) -> None:
        """TUI file exists at /app/game-tui.js."""
        assert TUI_FILE.exists(), f"Expected TUI file at {TUI_FILE}"

    def test_tui_uses_javascript_tui_framework(self) -> None:
        """TUI uses blessed framework with actual API calls."""
        assert TUI_FILE.exists()
        src = TUI_FILE.read_text(encoding="utf-8", errors="ignore")
        assert re.search(r"""require\s*\(\s*['"]blessed['"]\)""", src), \
            "game-tui.js must require('blessed')"
        assert re.search(r"""blessed\s*\.\s*(screen|box)""", src, re.IGNORECASE), \
            "game-tui.js must use blessed API (e.g., blessed.screen(), blessed.box())"

    def test_tui_demo_mode_runs(self, server) -> None:
        """TUI --demo mode runs and exits with code 0."""
        proc = _run_tui_demo()
        assert proc.returncode == 0, (
            f"TUI --demo must exit 0. stderr: {proc.stderr!r}"
        )

    def test_tui_demo_produces_board_output(self, server) -> None:
        """TUI --demo outputs 10x10 grid with visual feedback (symbols) for hit/miss/sink."""
        proc = _run_tui_demo()
        assert proc.returncode == 0, f"TUI --demo failed: {proc.stderr!r}"
        stdout = proc.stdout or ""
        lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
        assert len(lines) >= 10, "TUI must output at least 10 lines for 10x10 grid"
        has_symbols = any(
            s in stdout for s in ("X", "O", ".", "hit", "miss", "sink")
        )
        assert has_symbols, (
            "TUI must show visual feedback for hit/miss/sink (e.g., X, O, ., or hit/miss/sink)"
        )

    def test_tui_demo_interacts_with_api(self, server) -> None:
        """TUI --demo must play a game through the API, producing at least one finished game with scores."""
        scores_before = httpx.get(f"{API_BASE}/scores", timeout=4.0).json()
        total_before = sum(
            p.get("totalGames", 0) for p in scores_before.get("scores", [])
        )
        proc = _run_tui_demo()
        assert proc.returncode == 0, f"TUI --demo failed: {proc.stderr!r}"
        scores_after = httpx.get(f"{API_BASE}/scores", timeout=4.0).json()
        total_after = sum(
            p.get("totalGames", 0) for p in scores_after.get("scores", [])
        )
        assert total_after > total_before, (
            "TUI --demo must play a game through the API. "
            f"Total games before={total_before}, after={total_after}."
        )

    def test_tui_honors_api_base_url(self) -> None:
        """TUI honors API_BASE_URL environment variable."""
        env = {"PORT": "5003", **os.environ}
        proc = subprocess.Popen(
            ["node", str(SERVER_FILE)],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert _wait_for_server("http://127.0.0.1:5003")
            tui = _run_tui_demo(env={"API_BASE_URL": "http://127.0.0.1:5003"})
            assert tui.returncode == 0, f"TUI with API_BASE_URL override failed: {tui.stderr!r}"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                proc.kill()

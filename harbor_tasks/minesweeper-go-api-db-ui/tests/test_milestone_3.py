"""Tests for milestone 3. Run alone with: pytest tests/test_milestone_3.py"""

import os
import subprocess

from conftest import SERVER_BIN, TUI_BIN, _wait_for_server


def _run_tui_demo(env: dict | None = None) -> subprocess.CompletedProcess:
    """Run game-tui --demo and return the result."""
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        [str(TUI_BIN), "--demo"],
        cwd="/app",
        env=merged,
        text=True,
        capture_output=True,
        timeout=90,
    )


class TestMilestone3:
    """Milestone 3: Edit existing UI - TUI."""

    def test_tui_file_exists(self) -> None:
        """TUI binary exists at /app/game-tui."""
        assert TUI_BIN.exists(), f"Expected TUI binary at {TUI_BIN}"

    def test_tui_demo_mode_runs(self, server) -> None:
        """TUI --demo mode runs and exits with code 0."""
        proc = _run_tui_demo()
        assert proc.returncode == 0, f"TUI --demo must exit 0. stderr: {proc.stderr!r}"

    def test_tui_demo_produces_board_output(self, server) -> None:
        """TUI --demo outputs 16x16 grid with visual feedback for hidden/flagged/revealed."""
        proc = _run_tui_demo()
        assert proc.returncode == 0, f"TUI --demo failed: {proc.stderr!r}"
        stdout = proc.stdout or ""
        lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
        assert len(lines) >= 16, "TUI must output at least 16 lines for 16x16 grid"
        has_symbols = any(
            s in stdout for s in (".", "F", "0", "1", "2", "3", "4", "5", "6", "7", "8", "Minesweeper")
        )
        assert has_symbols, (
            "TUI must show visual feedback (. = hidden, F = flagged, 0-8 = revealed)"
        )

    def test_tui_honors_api_base_url(self, server) -> None:
        """TUI honors API_BASE_URL environment variable."""
        env = {"PORT": "5003", **os.environ}
        proc = subprocess.Popen(
            [str(SERVER_BIN)],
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

    def test_tui_uses_api_base_url_and_fails_when_unreachable(self, server) -> None:
        """TUI must use API_BASE_URL and fail when that endpoint is unreachable."""
        proc = _run_tui_demo(env={"API_BASE_URL": "http://127.0.0.1:5999"})
        assert proc.returncode != 0, "If API_BASE_URL points to an unreachable server, --demo should fail"

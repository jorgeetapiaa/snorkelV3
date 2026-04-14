"""Tests for milestone 3. Run alone with: pytest tests/test_m3.py"""

import os
import subprocess

import pytest

from conftest import (
    CLI_FILE,
    SERVER_FILE,
    TUI_FILE,
    _engine_path,
    _run_cli,
    _run_tui_demo,
    _wait_for_server,
)


@pytest.fixture(autouse=True, scope="module")
def _require_milestone2(server):
    """Milestone 3 requires milestone 2 artifacts (CLI) and milestone 1 (server)."""
    assert _engine_path().exists(), (
        "Milestone 1 prerequisite: game engine file must exist at "
        "/app/game_engine.js or /app/src/game_engine.js"
    )
    assert SERVER_FILE.exists(), (
        "Milestone 1 prerequisite: server file must exist at /app/server.js"
    )
    assert CLI_FILE.exists(), (
        "Milestone 2 prerequisite: CLI file must exist at /app/game-cli.js"
    )
    reg = _run_cli(["register", "--name", "M3PreCheck"])
    assert reg.returncode == 0, (
        "Milestone 2 prerequisite: CLI register command must work"
    )


class TestMilestone3:
    """Milestone 3: Node TUI."""

    def test_tui_file_exists(self) -> None:
        """TUI file exists at /app/game-tui.js."""
        assert TUI_FILE.exists(), f"Expected TUI file at {TUI_FILE}"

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
            s in stdout for s in ("X", "O", "hit", "miss", "sink", "|", "+")
        )
        assert has_symbols, (
            "TUI must show visual feedback for hit/miss/sink (e.g., X, O, |, +, or hit/miss/sink)"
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

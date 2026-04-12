"""Tests for milestone 4. Run alone with: pytest tests/test_m4.py"""

import json
import subprocess
from pathlib import Path

from conftest import DEMO_JS


def _run_demo() -> subprocess.CompletedProcess:
    """Run node /app/demo.js and return the result."""
    return subprocess.run(
        ["node", str(DEMO_JS)],
        cwd="/app",
        text=True,
        capture_output=True,
        timeout=90,
    )


class TestMilestone4:
    """Milestone 4: Automated demo player."""

    def test_demo_compiled_script_calls_game_http_api(self) -> None:
        """Demo player must call the HTTP API (fetch to /games), not only write output files."""
        dist_demo = Path("/app/dist/demo.js")
        assert dist_demo.exists(), "Expected compiled demo at /app/dist/demo.js"
        text = dist_demo.read_text(encoding="utf-8")
        assert "fetch" in text and "/games" in text, "Demo must use fetch against /games paths"

    def test_demo_script_exists(self) -> None:
        """Demo entrypoint exists at /app/demo.js."""
        assert DEMO_JS.exists(), f"Expected demo script at {DEMO_JS}"

    def test_demo_result_exists(self, server) -> None:
        """node /app/demo.js exits 0 and creates /app/output/demo_result.json."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0, f"demo.js must exit 0. stderr: {proc.stderr!r}"
        assert result_path.exists(), "demo_result.json must be created"

    def test_demo_result_structure(self, server) -> None:
        """demo_result.json has gameId, outcome, moves with valid values."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0, f"demo.js failed: {proc.stderr!r}"
        assert result_path.exists()
        data = json.loads(result_path.read_text())
        assert "gameId" in data, "demo_result must include gameId"
        assert "outcome" in data, "demo_result must include outcome"
        assert "moves" in data, "demo_result must include moves"
        assert data["outcome"] in ("won", "lost"), f"outcome must be won or lost, got {data['outcome']}"
        assert isinstance(data["moves"], int), "moves must be integer"
        assert data["moves"] > 0, "moves must be positive"

    def test_demo_completes_game(self, server) -> None:
        """Demo runs a full game and writes valid outcome."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0
        assert result_path.exists()
        data = json.loads(result_path.read_text())
        assert data["outcome"] in ("won", "lost")
        assert len(data["gameId"]) > 0
        assert data["moves"] >= 1

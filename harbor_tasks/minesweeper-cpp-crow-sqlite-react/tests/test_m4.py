"""Tests for milestone 4. Run alone with: pytest tests/test_m4.py"""

import json
import subprocess
from pathlib import Path

import pytest

from conftest import DEMO_BIN

RESULT_PATH = Path("/app/output/demo_result.json")


def _run_demo() -> subprocess.CompletedProcess:
    """Run /app/demo and return the result."""
    return subprocess.run(
        [str(DEMO_BIN)],
        cwd="/app",
        text=True,
        capture_output=True,
        timeout=90,
    )


@pytest.fixture(scope="module")
def demo_result(server):
    """Run demo once and return parsed JSON."""
    RESULT_PATH.unlink(missing_ok=True)
    proc = _run_demo()
    assert proc.returncode == 0, f"demo failed: {proc.stderr!r}"
    assert RESULT_PATH.exists(), "demo_result.json must be created"
    return json.loads(RESULT_PATH.read_text())


class TestMilestone4:
    """Milestone 4: Automated demo player."""

    def test_demo_script_exists(self) -> None:
        """Demo entrypoint exists at /app/demo."""
        assert DEMO_BIN.exists(), f"Expected demo binary at {DEMO_BIN}"

    def test_demo_result_exists(self, demo_result) -> None:
        """/app/demo exits 0 and creates /app/output/demo_result.json."""
        assert RESULT_PATH.exists(), "demo_result.json must be created"

    def test_demo_result_structure(self, demo_result) -> None:
        """demo_result.json has gameId, outcome, moves with valid values."""
        assert "gameId" in demo_result, "demo_result must include gameId"
        assert "outcome" in demo_result, "demo_result must include outcome"
        assert "moves" in demo_result, "demo_result must include moves"
        assert demo_result["outcome"] in ("won", "lost"), f"outcome must be won or lost, got {demo_result['outcome']}"
        assert isinstance(demo_result["moves"], int), "moves must be integer"
        assert demo_result["moves"] > 0, "moves must be positive"

    def test_demo_completes_game(self, demo_result) -> None:
        """Demo runs a full game and writes valid outcome."""
        assert demo_result["outcome"] in ("won", "lost")
        assert len(demo_result["gameId"]) > 0
        assert demo_result["moves"] >= 1

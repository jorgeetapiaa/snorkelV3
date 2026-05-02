"""Tests for milestone 4. Run alone with: pytest tests/test_m4.py"""

import json
import sqlite3
import subprocess
from pathlib import Path
from typing import Any

import pytest

from common_minesweeper import DEMO_JS, ledger_text

GAMES_DB = Path("/app/data/games.db")
ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def publish_milestone4_report() -> None:
    """Print milestone 4 configuration and ledger summary."""
    print("\nminesweeper_m4 phase=demo_player")
    yield
    print("\nminesweeper_m4_ledger")
    print(ledger_text(ROWS))


def _assert_demo_game_id_persisted(game_id: str, expected_outcome: str) -> None:
    """demo_result gameId must refer to a real row with matching terminal state (anti-cheat)."""
    assert GAMES_DB.exists(), "Expected /app/data/games.db for persisted games"
    conn = sqlite3.connect(str(GAMES_DB))
    try:
        row = conn.execute("SELECT state FROM games WHERE id = ?", (game_id,)).fetchone()
        assert row is not None, "demo gameId must exist in SQLite games table"
        assert row[0] == expected_outcome, f"games.state must match demo outcome; got {row[0]!r}"
    finally:
        conn.close()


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
        _assert_demo_game_id_persisted(data["gameId"], data["outcome"])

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
        _assert_demo_game_id_persisted(data["gameId"], data["outcome"])

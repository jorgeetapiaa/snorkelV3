"""Tests for milestone 4. Run alone with: pytest tests/test_m4.py"""

import json
import shutil
import subprocess
from pathlib import Path

from conftest import DEMO_BIN


def _run_demo() -> subprocess.CompletedProcess:
    """Run /app/demo and return the result."""
    return subprocess.run(
        [str(DEMO_BIN)],
        cwd="/app",
        text=True,
        capture_output=True,
        timeout=90,
    )


class TestMilestone4:
    """Milestone 4: Automated demo player."""

    def test_demo_binary_exists(self) -> None:
        """Demo binary exists at /app/demo."""
        assert DEMO_BIN.exists(), f"Expected demo binary at {DEMO_BIN}"

    def test_demo_creates_output_directory(self, server) -> None:
        """Demo creates /app/output directory if it does not exist."""
        output_dir = Path("/app/output")
        if output_dir.exists():
            shutil.rmtree(output_dir)
        proc = _run_demo()
        assert proc.returncode == 0, f"demo must exit 0. stderr: {proc.stderr!r}"
        assert output_dir.exists() and output_dir.is_dir(), (
            "Demo must create /app/output directory before writing"
        )
        assert (output_dir / "demo_result.json").exists(), (
            "Demo must write demo_result.json in /app/output"
        )

    def test_demo_result_exists(self, server) -> None:
        """/app/demo exits 0 and creates /app/output/demo_result.json."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0, f"demo must exit 0. stderr: {proc.stderr!r}"
        assert result_path.exists(), "demo_result.json must be created"

    def test_demo_result_structure(self, server) -> None:
        """demo_result.json has gameId, outcome, moves with valid values."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0, f"demo failed: {proc.stderr!r}"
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

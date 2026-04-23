"""Milestone 1: store and query subcommands."""
import json
import subprocess
from pathlib import Path

BINARY = "/app/bin/splice-tracker"
DB_PATH = "/tmp/test_m1_db"


def _store_bl01():
    """Load BL-01 data into a fresh Sled database."""
    subprocess.run(
        [
            BINARY, "store",
            "--db", DB_PATH,
            "--belt-config", "/app/data/belts/BL-01.json",
            "--splices", "/app/data/splices/BL-01_splices.csv",
            "--tension", "/app/data/tension/BL-01_tension.csv",
            "--temperature", "/app/data/temperature/BL-01_temp.csv",
        ],
        check=True,
        capture_output=True,
    )


class TestMilestone1:
    """Tests for store and query subcommands."""

    def test_binary_exists(self) -> None:
        """the splice-tracker binary exists and is executable."""
        p = Path(BINARY)
        assert p.exists(), f"{BINARY} does not exist"
        assert p.stat().st_mode & 0o111, f"{BINARY} is not executable"

    def test_store_exits_zero(self) -> None:
        """store subcommand exits successfully."""
        result = subprocess.run(
            [
                BINARY, "store",
                "--db", "/tmp/test_m1_store_db",
                "--belt-config", "/app/data/belts/BL-01.json",
                "--splices", "/app/data/splices/BL-01_splices.csv",
                "--tension", "/app/data/tension/BL-01_tension.csv",
                "--temperature", "/app/data/temperature/BL-01_temp.csv",
            ],
            capture_output=True,
        )
        assert result.returncode == 0, (
            f"store exited with {result.returncode}: {result.stderr.decode()}"
        )

    def test_query_returns_valid_json(self) -> None:
        """query subcommand returns valid json for a stored splice."""
        _store_bl01()
        result = subprocess.run(
            [BINARY, "query", "--db", DB_PATH, "--splice", "S001"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, (
            f"query exited with {result.returncode}: {result.stderr}"
        )
        data = json.loads(result.stdout.strip())
        assert isinstance(data, dict), "query output is not a JSON object"

    def test_query_splice_fields(self) -> None:
        """query output contains all required fields with correct values."""
        _store_bl01()
        result = subprocess.run(
            [BINARY, "query", "--db", DB_PATH, "--splice", "S002"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(result.stdout.strip())
        assert data["splice_id"] == "S002"
        assert data["belt_id"] == "BL-01"
        assert abs(data["position_m"] - 450.0) < 0.01
        assert data["type"] == "mechanical"
        assert abs(data["tensile_strength_mpa"] - 10.0) < 0.01

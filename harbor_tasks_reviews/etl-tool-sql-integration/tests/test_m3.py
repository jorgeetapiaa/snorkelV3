"""Tests for milestone 3 (CLI end-to-end load)."""

from __future__ import annotations

import sqlite3
import subprocess
from pathlib import Path


def _etl_script_path() -> Path:
    candidate = Path("/app/etl_tool.sh")
    if candidate.exists():
        return candidate
    return Path(__file__).resolve().parents[1] / "environment" / "app" / "etl_tool.sh"


def _seed_source_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE sales (customer_name TEXT NOT NULL, amount REAL NOT NULL)")
    conn.executemany(
        "INSERT INTO sales (customer_name, amount) VALUES (?, ?)",
        [("Ava", 120.0), ("Ben", 70.0), ("Ava", 80.0), ("Cara", 300.0)],
    )
    conn.commit()
    conn.close()


class TestMilestone3:
    def test_cli_runs_end_to_end_and_loads_target(self, tmp_path: Path) -> None:
        """Full run succeeds, prints summary, and enforces the required `customer_totals` schema."""
        source_db = tmp_path / "source.db"
        target_db = tmp_path / "target.db"
        _seed_source_db(source_db)
        script = _etl_script_path()

        result = subprocess.run(
            [
                "bash",
                str(script),
                "run",
                "--source",
                str(source_db),
                "--target",
                str(target_db),
                "--min-amount",
                "100",
            ],
            check=False,
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0, result.stderr
        assert "ETL completed: extracted=4, loaded=2" in result.stdout

        conn = sqlite3.connect(target_db)
        table_info = conn.execute("PRAGMA table_info(customer_totals)").fetchall()
        rows = conn.execute(
            "SELECT customer_name, total_amount, transaction_count FROM customer_totals ORDER BY customer_name"
        ).fetchall()
        conn.close()

        assert table_info == [
            (0, "customer_name", "TEXT", 0, None, 1),
            (1, "total_amount", "REAL", 1, None, 0),
            (2, "transaction_count", "INTEGER", 1, None, 0),
        ]
        assert rows == [("Ava", 120.0, 1), ("Cara", 300.0, 1)]

"""Tests for milestone 1 (database extraction module)."""

from __future__ import annotations

import sqlite3
import subprocess
from pathlib import Path


def _etl_script() -> Path:
    candidate = Path("/app/etl_tool.sh")
    if candidate.exists():
        return candidate
    return Path(__file__).resolve().parents[1] / "environment" / "app" / "etl_tool.sh"


def _build_source_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE sales (customer_name TEXT NOT NULL, amount REAL NOT NULL)")
    conn.executemany(
        "INSERT INTO sales (customer_name, amount) VALUES (?, ?)",
        [("Ava", 120.0), ("Ben", 70.0), ("Ava", 35.0), ("Cara", 300.0)],
    )
    conn.commit()
    conn.close()


class TestMilestone1:
    def test_extract_outputs_all_rows(self, tmp_path: Path) -> None:
        """Verify extract writes every row from the query to the output CSV in order."""
        source_db = tmp_path / "source.db"
        output_csv = tmp_path / "extract.csv"
        _build_source_db(source_db)
        script = _etl_script()

        result = subprocess.run(
            [
                "bash",
                str(script),
                "extract",
                "--source",
                str(source_db),
                "--query",
                "SELECT customer_name, amount FROM sales ORDER BY rowid;",
                "--output",
                str(output_csv),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        lines = output_csv.read_text().strip().splitlines()
        assert lines == ["Ava,120.0", "Ben,70.0", "Ava,35.0", "Cara,300.0"]

    def test_extract_honors_query_filter(self, tmp_path: Path) -> None:
        """Verify extract passes the caller-supplied WHERE clause so only matching rows are emitted."""
        source_db = tmp_path / "source.db"
        output_csv = tmp_path / "extract_filtered.csv"
        _build_source_db(source_db)
        script = _etl_script()

        result = subprocess.run(
            [
                "bash",
                str(script),
                "extract",
                "--source",
                str(source_db),
                "--query",
                "SELECT customer_name, amount FROM sales WHERE amount >= 200 ORDER BY rowid;",
                "--output",
                str(output_csv),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        assert output_csv.read_text().strip().splitlines() == ["Cara,300.0"]

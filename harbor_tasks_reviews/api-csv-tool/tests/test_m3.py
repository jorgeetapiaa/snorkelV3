"""Tests for milestone 3. Run this file alone to verify only milestone 3: pytest tests/test_m3.py"""

import builtins
import json
import sqlite3
import runpy
from unittest import mock
from pathlib import Path
import os

REQUIRED_LOG_COLUMNS = frozenset(
    {"id", "timestamp", "level", "source", "message"}
)


class TestMilestone3:
    """Tests for milestone 3: Automate Visualization with Superset."""

    def test_superset_script_exists_at_expected_path(self) -> None:
        """The Superset automation script exists at /app/scripts/superset_automate.py."""
        script_path = Path("/app/scripts/superset_automate.py")
        assert script_path.exists(), (
            f"Superset script must exist at {script_path}"
        )

    def test_superset_script_uses_absolute_paths(self) -> None:
        """The Superset script uses absolute paths for CSV input and output."""
        script_path = Path("/app/scripts/superset_automate.py")
        assert script_path.exists(), "superset_automate.py must exist"
        content = script_path.read_text()
        # The script must at least reference output paths.
        assert "/app/output" in content, (
            "superset_automate.py must use absolute output paths under /app/output"
        )
        assert "/app/output/logs.csv" in content, (
            "superset_automate.py must reference /app/output/logs.csv as its input source"
        )

    def test_logs_dataset_json_has_required_schema(self) -> None:
        """The dataset JSON has full schema: table_name, schema, columns (with column_name, type), database_uri or database_id."""
        dataset_path = Path("/app/output/logs_dataset.json")
        assert dataset_path.exists(), f"Dataset definition {dataset_path} does not exist"
        data = json.loads(dataset_path.read_text())
        assert data.get("table_name") == "logs"
        assert "schema" in data, "Dataset must include schema field (e.g. 'main')"
        assert "columns" in data and isinstance(data["columns"], list)
        if "database_uri" in data:
            uri = data["database_uri"]
            assert uri == "sqlite:////app/data/logs.db", (
                f"database_uri must be sqlite:////app/data/logs.db, got {uri!r}"
            )
        elif "database_id" in data:
            assert isinstance(data["database_id"], int), (
                f"database_id must be integer, got {type(data['database_id'])}"
            )
        else:
            raise AssertionError("Dataset must include database_uri or database_id")
        col_names = [c["column_name"] for c in data["columns"]]
        assert REQUIRED_LOG_COLUMNS.issubset(set(col_names))
        for col in data["columns"]:
            assert "column_name" in col and "type" in col, (
                f"Each column must have column_name and type, got {col}"
            )

    def test_logs_dataset_json_exists(self) -> None:
        """The Superset dataset definition file exists at /app/output/logs_dataset.json."""
        dataset_path = Path("/app/output/logs_dataset.json")
        assert dataset_path.exists(), f"Dataset definition {dataset_path} does not exist"
        data = json.loads(dataset_path.read_text())
        assert "table_name" in data
        assert data["table_name"] == "logs"
        assert "columns" in data
        col_names = [c["column_name"] for c in data["columns"]]
        assert "id" in col_names
        assert "timestamp" in col_names
        assert "level" in col_names
        assert "source" in col_names
        assert "message" in col_names

    def test_superset_dataset_columns_align_with_sqlite_logs_table(self) -> None:
        """Dataset JSON lists required columns and only names that exist on logs in SQLite."""
        db_path = Path("/app/data/logs.db")
        dataset_path = Path("/app/output/logs_dataset.json")
        assert db_path.exists(), "SQLite DB must exist"
        assert dataset_path.exists(), "logs_dataset.json must exist"
        conn = sqlite3.connect(str(db_path))
        cur = conn.execute("PRAGMA table_info(logs)")
        db_columns = {row[1] for row in cur.fetchall()}
        conn.close()
        data = json.loads(dataset_path.read_text())
        json_columns = {c["column_name"] for c in data.get("columns", [])}
        assert REQUIRED_LOG_COLUMNS.issubset(json_columns), (
            f"Dataset columns must include all of {set(REQUIRED_LOG_COLUMNS)}, got {json_columns}"
        )
        unknown = json_columns - db_columns
        assert not unknown, (
            f"Each column_name in dataset JSON must exist on logs table; unknown: {unknown}"
        )

    def test_logs_dataset_column_types_match_sqlite(self) -> None:
        """Each column's type in logs_dataset.json matches SQLite PRAGMA table_info types."""
        db_path = Path("/app/data/logs.db")
        dataset_path = Path("/app/output/logs_dataset.json")
        assert db_path.exists(), "SQLite DB must exist"
        assert dataset_path.exists(), "logs_dataset.json must exist"
        conn = sqlite3.connect(str(db_path))
        cur = conn.execute("PRAGMA table_info(logs)")
        db_types = {row[1]: (row[2] or "").upper() for row in cur.fetchall()}
        conn.close()
        data = json.loads(dataset_path.read_text())
        for col in data.get("columns", []):
            name = col["column_name"]
            assert name in db_types, f"Unknown column {name!r} in dataset JSON"
            jt = str(col.get("type", "")).upper()
            dt = db_types[name]
            assert jt == dt, (
                f"Column {name!r}: JSON type {jt!r} must match SQLite declared type {dt!r}"
            )

    def test_superset_done_marker_exists(self) -> None:
        """The success marker exists at /app/output/superset_done.txt with content 'ok'."""
        marker_path = Path("/app/output/superset_done.txt")
        assert marker_path.exists(), f"Marker file {marker_path} does not exist"
        content = marker_path.read_text().strip()
        assert content == "ok", f"Expected 'ok' in marker, got '{content}'"

    def test_superset_script_references_csv_absolute_path(self) -> None:
        """superset_automate.py must reference /app/output/logs.csv explicitly."""
        script_path = Path("/app/scripts/superset_automate.py")
        assert script_path.exists(), f"Expected {script_path} to exist"
        content = script_path.read_text()
        has_csv = "/app/output/logs.csv" in content
        assert has_csv, "superset_automate.py must reference /app/output/logs.csv"

    def test_superset_automate_py_executes_successfully(self) -> None:
        """Running /app/scripts/superset_automate.py must read /app/output/logs.csv and succeed.

        This test also ensures the script regenerates outputs from a fresh state.
        """
        script_path = Path("/app/scripts/superset_automate.py")
        assert script_path.exists(), f"Expected {script_path} to exist"
        csv_path = Path("/app/output/logs.csv")
        assert csv_path.exists(), "M3 depends on M2 output: /app/output/logs.csv must exist"

        # Ensure the script actually generates outputs (not relying on pre-existing files).
        dataset_path = Path("/app/output/logs_dataset.json")
        marker_path = Path("/app/output/superset_done.txt")
        if dataset_path.exists():
            dataset_path.unlink()
        if marker_path.exists():
            marker_path.unlink()

        # Validate the script actually reads the required CSV path.
        read_csv_path: str | None = None
        real_open = builtins.open

        def tracking_open(file, mode="r", *args, **kwargs):
            nonlocal read_csv_path
            try:
                path = os.fspath(file)
            except TypeError:
                path = None
            if (
                path == str(csv_path)
                and isinstance(mode, str)
                and ("r" in mode or "+" in mode)
            ):
                read_csv_path = path
            return real_open(file, mode, *args, **kwargs)

        with mock.patch("builtins.open", side_effect=tracking_open):
            # runpy will raise if the script errors; that's equivalent to a non-zero exit.
            try:
                runpy.run_path(str(script_path), run_name="__main__")
            except SystemExit as e:
                # The task instructions require running via `python3 ...` and exiting 0.
                # `runpy.run_path` propagates SystemExit; treat code 0 / None as success.
                code = getattr(e, "code", None)
                if code is None or code == 0:
                    pass
                else:
                    raise

        assert read_csv_path == str(csv_path), (
            f"superset_automate.py must read CSV from {csv_path}, "
            f"but no read of that path was observed"
        )

        assert dataset_path.exists(), "superset_automate.py must recreate logs_dataset.json"
        assert marker_path.exists(), "superset_automate.py must recreate superset_done.txt"
        assert marker_path.read_text().strip() == "ok", "superset_done.txt must contain 'ok'"

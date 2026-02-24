"""Tests for milestone 2. Run this file alone to verify only milestone 2: pytest tests/test_m2.py"""

import json
import sqlite3
from pathlib import Path


class TestMilestone2:
    """Tests for milestone 2: Implement database interaction for players, games, and scores."""

    def test_database_file_exists(self) -> None:
        """SQLite database exists at /app/data/games.db."""
        db_path = Path("/app/data/games.db")
        assert db_path.exists(), f"Expected database at {db_path}"

    def test_required_tables_exist(self) -> None:
        """Database contains required tables: players, games, shots, scores with expected columns."""
        db_path = "/app/data/games.db"
        if not Path(db_path).exists():
            raise AssertionError("Database file not found at /app/data/games.db")
        conn = sqlite3.connect(db_path)
        try:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = {row[0] for row in cur.fetchall()}
            for required in ("players", "games", "shots", "scores"):
                assert required in tables, f"Required table '{required}' not found. Found: {tables}"
            # Check players columns
            cur = conn.execute("PRAGMA table_info(players)")
            cols = {row[1] for row in cur.fetchall()}
            assert "id" in cols or "name" in cols, f"players table should have id/name columns, got {cols}"
            # Check games columns
            cur = conn.execute("PRAGMA table_info(games)")
            cols = {row[1] for row in cur.fetchall()}
            assert "id" in cols, f"games table should have id column, got {cols}"
            # Check shots columns
            cur = conn.execute("PRAGMA table_info(shots)")
            cols = {row[1] for row in cur.fetchall()}
            assert "game_id" in cols and "row" in cols and "col" in cols, (
                f"shots table should have game_id, row, col; got {cols}"
            )
            # Check scores columns
            cur = conn.execute("PRAGMA table_info(scores)")
            cols = {row[1] for row in cur.fetchall()}
            assert "player_id" in cols, f"scores table should have player_id column, got {cols}"
        finally:
            conn.close()

    def test_dependencies_pinned(self) -> None:
        """All npm dependencies use exact versions (no ^ or ~) so builds are reproducible."""
        pkg_path = Path("/app/package.json")
        assert pkg_path.exists(), "package.json not found at /app/package.json"
        data = json.loads(pkg_path.read_text())
        deps = dict(data.get("dependencies", {}))
        assert deps, "No dependencies found in package.json"
        for name, ver in deps.items():
            assert isinstance(ver, str), f"Version for {name} should be string: {ver!r}"
            assert not ver.lstrip().startswith(("^", "~")), (
                f"Dependency {name} must be pinned (no ^ or ~): got {ver!r}"
            )

    def test_uses_better_sqlite3(self) -> None:
        """Application uses better-sqlite3 for SQLite persistence (per instruction)."""
        pkg_path = Path("/app/package.json")
        assert pkg_path.exists(), "package.json not found at /app/package.json"
        data = json.loads(pkg_path.read_text())
        deps = dict(data.get("dependencies", {}))
        assert "better-sqlite3" in deps, (
            f"Instruction requires better-sqlite3 for SQLite. dependencies: {list(deps.keys())}"
        )

    def test_uses_express(self) -> None:
        """Application uses Express for the REST API (per instruction)."""
        pkg_path = Path("/app/package.json")
        assert pkg_path.exists(), "package.json not found at /app/package.json"
        data = json.loads(pkg_path.read_text())
        deps = dict(data.get("dependencies", {}))
        assert "express" in deps, (
            f"Instruction requires Express for the API. dependencies: {list(deps.keys())}"
        )

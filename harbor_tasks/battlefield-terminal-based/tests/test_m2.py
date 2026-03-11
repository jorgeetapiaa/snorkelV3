"""Tests for milestone 2. Run this file alone to verify only milestone 2."""

import json
import sqlite3
from pathlib import Path


class TestMilestone2:
    """Milestone 2: SQLite persistence and schema requirements."""

    def test_database_file_exists(self) -> None:
        """SQLite database exists at /app/data/games.db."""
        db_path = Path("/app/data/games.db")
        assert db_path.exists(), f"Expected database file at {db_path}"

    def test_data_directory_exists(self) -> None:
        """Data directory exists at /app/data."""
        data_dir = Path("/app/data")
        assert data_dir.exists() and data_dir.is_dir(), "Expected /app/data directory."

    def test_required_tables_and_columns_exist(self) -> None:
        """Database has required tables and snake_case columns."""
        db_path = "/app/data/games.db"
        conn = sqlite3.connect(db_path)
        try:
            cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = {row[0] for row in cur.fetchall()}
            for required in ("players", "games", "shots", "scores"):
                assert required in tables, f"Required table '{required}' missing. Found {tables}"

            players_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(players)").fetchall()
            }
            assert {"id", "name"}.issubset(players_cols), (
                f"players table must include id and name. Found {players_cols}"
            )

            games_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(games)").fetchall()
            }
            assert {"id", "player1_id", "player2_id", "status"}.issubset(games_cols), (
                "games table must include id/player1_id/player2_id/status"
            )

            shots_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(shots)").fetchall()
            }
            assert {"game_id", "row", "col"}.issubset(shots_cols), (
                f"shots table must include game_id, row, col. Found {shots_cols}"
            )

            scores_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(scores)").fetchall()
            }
            assert {"player_id", "wins", "total_games"}.issubset(scores_cols), (
                f"scores table must include player_id, wins, total_games. Found {scores_cols}"
            )
        finally:
            conn.close()

    def test_dependencies_are_pinned_and_present(self) -> None:
        """package.json pins dependencies and includes express + better-sqlite3."""
        pkg_path = Path("/app/package.json")
        assert pkg_path.exists(), "Expected /app/package.json"
        pkg = json.loads(pkg_path.read_text())
        deps = dict(pkg.get("dependencies", {}))
        assert "express" in deps, "express dependency is required"
        assert "better-sqlite3" in deps, "better-sqlite3 dependency is required"
        for name, version in {**deps, **dict(pkg.get("devDependencies", {}))}.items():
            assert isinstance(version, str), f"{name} version must be a string"
            assert not version.lstrip().startswith(("^", "~")), (
                f"{name} must be pinned exactly (no ^ or ~): {version!r}"
            )

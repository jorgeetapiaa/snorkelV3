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

    def test_data_directory_exists(self) -> None:
        """Data directory /app/data exists (create if it does not exist per instruction)."""
        data_dir = Path("/app/data")
        assert data_dir.exists() and data_dir.is_dir(), (
            "Expected /app/data directory to exist (instruction: create if it does not exist)"
        )

    def test_required_tables_exist(self) -> None:
        """Database contains required tables with snake_case columns per instruction."""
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
            # Check players columns (snake_case: id, name)
            cur = conn.execute("PRAGMA table_info(players)")
            cols = {row[1] for row in cur.fetchall()}
            assert "id" in cols, f"players table must have id column (snake_case), got {cols}"
            assert "name" in cols, f"players table must have name column, got {cols}"
            assert "playerId" not in cols, f"players must use snake_case (id), not camelCase (playerId); got {cols}"
            # Check games columns (snake_case: id, player1_id, player2_id)
            cur = conn.execute("PRAGMA table_info(games)")
            cols = {row[1] for row in cur.fetchall()}
            assert "id" in cols, f"games table must have id column, got {cols}"
            assert "player1_id" in cols, f"games table must have player1_id (snake_case), got {cols}"
            assert "player2_id" in cols, f"games table must have player2_id (snake_case), got {cols}"
            assert "status" in cols or "state" in cols, (
                f"games table must have status or state column (per instruction), got {cols}"
            )
            assert "gameId" not in cols, f"games must use snake_case (id), not camelCase (gameId); got {cols}"
            # Check shots columns (snake_case: game_id, row, col)
            cur = conn.execute("PRAGMA table_info(shots)")
            cols = {row[1] for row in cur.fetchall()}
            assert "game_id" in cols and "row" in cols and "col" in cols, (
                f"shots table must have game_id, row, col (snake_case); got {cols}"
            )
            assert "gameId" not in cols, f"shots must use snake_case (game_id), not camelCase (gameId); got {cols}"
            # Check scores columns (snake_case: player_id, wins, total_games)
            cur = conn.execute("PRAGMA table_info(scores)")
            cols = {row[1] for row in cur.fetchall()}
            assert "player_id" in cols, f"scores table must have player_id column, got {cols}"
            assert "wins" in cols, f"scores table must have wins column, got {cols}"
            assert "total_games" in cols, f"scores table must have total_games column (snake_case), got {cols}"
            assert "playerId" not in cols, f"scores must use snake_case (player_id), not camelCase (playerId); got {cols}"
            assert "totalGames" not in cols, f"scores must use snake_case (total_games), not camelCase (totalGames); got {cols}"
        finally:
            conn.close()

    def test_dependencies_pinned(self) -> None:
        """All npm dependencies and devDependencies use exact versions (no ^ or ~) so builds are reproducible."""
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
        dev_deps = dict(data.get("devDependencies", {}))
        for name, ver in dev_deps.items():
            assert isinstance(ver, str), f"devDependency {name} version should be string: {ver!r}"
            assert not ver.lstrip().startswith(("^", "~")), (
                f"devDependency {name} must be pinned (no ^ or ~): got {ver!r}"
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

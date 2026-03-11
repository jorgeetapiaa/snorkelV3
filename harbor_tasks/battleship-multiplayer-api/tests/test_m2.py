"""Tests for milestone 2. Run this file alone to verify only milestone 2: pytest tests/test_m2.py"""

import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


class TestMilestone2:
    """Tests for milestone 2: Implement database interaction for players, games, and scores."""

    _server_proc: subprocess.Popen | None = None
    _base_url = "http://localhost:3112"

    @classmethod
    def _start_server(cls) -> None:
        """Start server so startup-initialized DB artifacts can be validated."""
        if cls._server_proc is not None:
            return
        env = {"PORT": "3112", **os.environ}
        cls._server_proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        for _ in range(30):
            try:
                with urlopen(f"{cls._base_url}/health", timeout=1.0) as response:
                    if response.status == 200:
                        return
            except (URLError, TimeoutError, OSError):
                pass
            time.sleep(0.2)
        cls._stop_server()
        raise RuntimeError("Server did not become ready for milestone 2 DB checks")

    @classmethod
    def _stop_server(cls) -> None:
        """Stop server process started for milestone 2 checks."""
        if cls._server_proc is None:
            return
        try:
            cls._server_proc.terminate()
            cls._server_proc.wait(timeout=2)
        except Exception:
            pass
        finally:
            cls._server_proc = None

    @classmethod
    def teardown_class(cls) -> None:
        cls._stop_server()

    def test_database_file_exists(self) -> None:
        """SQLite database exists at /app/data/games.db."""
        self._start_server()
        db_path = Path("/app/data/games.db")
        assert db_path.exists(), f"Expected database at {db_path}"

    def test_data_directory_exists(self) -> None:
        """Data directory /app/data exists (create if it does not exist per instruction)."""
        self._start_server()
        data_dir = Path("/app/data")
        assert data_dir.exists() and data_dir.is_dir(), (
            "Expected /app/data directory to exist (instruction: create if it does not exist)"
        )

    def test_required_tables_exist(self) -> None:
        """Database contains required tables with snake_case columns per instruction."""
        self._start_server()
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
        """Application uses better-sqlite3 dependency and references it in implementation code."""
        pkg_path = Path("/app/package.json")
        assert pkg_path.exists(), "package.json not found at /app/package.json"
        data = json.loads(pkg_path.read_text())
        deps = dict(data.get("dependencies", {}))
        assert "better-sqlite3" in deps, (
            f"Instruction requires better-sqlite3 for SQLite. dependencies: {list(deps.keys())}"
        )

        # Enforce actual usage in source (not package.json-only declaration).
        js_files = []
        for pattern in ("*.js", "*.cjs", "*.mjs"):
            js_files.extend(Path("/app").rglob(pattern))
        code_files = [p for p in js_files if "node_modules" not in p.parts]
        assert code_files, "No JavaScript source files found under /app"
        usage_found = False
        usage_hints = []
        for path in code_files:
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if "better-sqlite3" in text:
                usage_found = True
                usage_hints.append(str(path))
                # Stronger signal: import/require + DB open call pattern.
                has_import = "require('better-sqlite3')" in text or "require(\"better-sqlite3\")" in text
                has_esm_import = "from 'better-sqlite3'" in text or 'from "better-sqlite3"' in text
                has_db_open = "new Database(" in text or "betterSqlite3(" in text or "sqlite(" in text
                if has_import or has_esm_import:
                    if has_db_open:
                        return
        assert usage_found, (
            "better-sqlite3 must be referenced in implementation code, not only in package.json"
        )
        raise AssertionError(
            "Found better-sqlite3 mention but no clear DB initialization usage pattern. "
            f"Files with mention: {usage_hints}"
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

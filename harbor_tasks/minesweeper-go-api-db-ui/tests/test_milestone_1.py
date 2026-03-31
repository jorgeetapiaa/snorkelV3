"""Tests for milestone 1. Run alone with: pytest tests/test_milestone_1.py"""

import os
import re
import sqlite3
import subprocess
import time
from pathlib import Path

import httpx

from conftest import API_BASE, SERVER_BIN, _engine_path, _create_game


class TestMilestone1:
    """Milestone 1: Game engine + SQLite backend + API."""

    def test_server_default_port_and_bind(self) -> None:
        """Server uses default port 5000 and binds to 0.0.0.0."""
        env = os.environ.copy()
        env.pop("PORT", None)
        proc = subprocess.Popen(
            [str(SERVER_BIN)],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            deadline = time.time() + 8.0
            ready = False
            while time.time() < deadline:
                try:
                    r = httpx.get(f"{API_BASE}/health", timeout=1.0)
                    if r.status_code == 200:
                        ready = True
                        break
                except Exception:
                    pass
                time.sleep(0.2)
            assert ready, "Server must listen on default http://127.0.0.1:5000 when PORT is unset"

            server_source = Path("/app/cmd/server/main.go")
            if server_source.exists():
                src = server_source.read_text(encoding="utf-8", errors="ignore")
                assert "0.0.0.0" in src, "Server source must bind to 0.0.0.0"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert _engine_path().exists(), "Expected /app/game_engine.go or /app/engine/game.go"

    def test_num_mines_is_40(self) -> None:
        """Engine config defines exactly 40 mines."""
        source = _engine_path().read_text(encoding="utf-8", errors="ignore")
        assert re.search(r"\bNumMines\s*=\s*40\b", source), "Engine must configure exactly 40 mines"

    def test_http_server(self, server) -> None:
        """Server binary exists and responds to /health."""
        assert SERVER_BIN.exists()
        r = httpx.get(f"{API_BASE}/health", timeout=2.0)
        assert r.status_code == 200

    def test_create_game(self, server) -> None:
        """POST /games creates game and returns gameId."""
        r = httpx.post(f"{API_BASE}/games", timeout=4.0)
        assert r.status_code == 201
        data = r.json()
        assert "gameId" in data
        assert isinstance(data["gameId"], str)
        assert len(data["gameId"]) > 0

    def test_get_game(self, server) -> None:
        """GET /games/:gameId returns game status."""
        game_id = _create_game()
        r = httpx.get(f"{API_BASE}/games/{game_id}", timeout=4.0)
        assert r.status_code == 200
        data = r.json()
        assert "gameId" in data or "state" in data

    def test_get_board(self, server) -> None:
        """GET /games/:gameId/board returns 16x16 board."""
        game_id = _create_game()
        r = httpx.get(f"{API_BASE}/games/{game_id}/board", timeout=4.0)
        assert r.status_code == 200
        data = r.json()
        assert "board" in data
        board = data["board"]
        assert len(board) == 16
        for row in board:
            assert len(row) == 16
            for cell in row:
                assert cell in (-1, -2) or 0 <= cell <= 8

    def test_reveal_flow(self, server) -> None:
        """POST /games/:gameId/reveal works and returns board, gameOver, won, lost."""
        game_id = _create_game()
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 8, "col": 8},
            timeout=4.0,
        )
        assert r.status_code == 200
        data = r.json()
        assert "board" in data
        assert "gameOver" in data
        assert "won" in data
        assert "lost" in data
        assert isinstance(data["gameOver"], bool)

    def test_first_reveal_safety(self, server) -> None:
        """First reveal does not immediately lose the game."""
        game_id = _create_game()
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 8, "col": 8},
            timeout=4.0,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["lost"] is False, "First reveal must never trigger an immediate mine loss"

    def test_cascade_reveal_behavior(self, server) -> None:
        """At least one reveal operation triggers multi-cell cascade expansion."""
        cascaded = False
        for _ in range(6):
            game_id = _create_game()
            revealed_before = 0
            for row in range(16):
                for col in range(16):
                    resp = httpx.post(
                        f"{API_BASE}/games/{game_id}/reveal",
                        json={"row": row, "col": col},
                        timeout=4.0,
                    )
                    if resp.status_code != 200:
                        continue
                    board = resp.json()["board"]
                    revealed_after = sum(1 for line in board for cell in line if cell >= 0)
                    if revealed_after - revealed_before > 1:
                        cascaded = True
                        break
                    revealed_before = revealed_after
                if cascaded:
                    break
            if cascaded:
                break
        assert cascaded, "Cascade reveal should reveal multiple cells when a 0-adjacent cell is revealed"

    def test_data_directory_and_db_exist(self, server) -> None:
        """Database is persisted at /app/data/games.db."""
        assert Path("/app/data").exists() and Path("/app/data").is_dir()
        assert Path("/app/data/games.db").exists()

    def test_required_tables(self, server) -> None:
        """Required games table exists with snake_case columns."""
        conn = sqlite3.connect("/app/data/games.db")
        try:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            assert "games" in tables
            cols = {row[1] for row in conn.execute("PRAGMA table_info(games)").fetchall()}
            assert "id" in cols
            assert "state" in cols
        finally:
            conn.close()

    def test_startup_initialization_idempotent(self, server) -> None:
        """Server can start repeatedly without failing DB initialization."""
        env = os.environ.copy()
        env["PORT"] = "5008"
        proc = subprocess.Popen(
            [str(SERVER_BIN)],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            deadline = time.time() + 8.0
            ready = False
            while time.time() < deadline:
                try:
                    r = httpx.get("http://127.0.0.1:5008/health", timeout=1.0)
                    if r.status_code == 200:
                        ready = True
                        break
                except Exception:
                    pass
                time.sleep(0.2)
            assert ready, "Re-starting server with existing /app/data/games.db must remain healthy"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()

    def test_404_missing_game(self, server) -> None:
        """GET /games/:gameId returns 404 for missing game."""
        r = httpx.get(f"{API_BASE}/games/nonexistent-game-id", timeout=4.0)
        assert r.status_code == 404
        assert "application/json" in r.headers.get("content-type", "").lower()

    def test_api_responses_json(self, server) -> None:
        """API responses return JSON with Content-Type application/json."""
        game_id = _create_game()
        for method, path in [
            (httpx.get, "/health"),
            (httpx.get, f"/games/{game_id}"),
            (httpx.get, f"/games/{game_id}/board"),
        ]:
            r = method(f"{API_BASE}{path}", timeout=4.0)
            assert "application/json" in r.headers.get("content-type", "").lower()
            r.json()

    def test_go_mod_dependencies_pinned(self) -> None:
        """Go module dependencies are pinned to exact versions when present."""
        go_mod = Path("/app/go.mod")
        assert go_mod.exists(), "Expected /app/go.mod"
        text = go_mod.read_text(encoding="utf-8", errors="ignore")

        requires: list[str] = []
        in_require_block = False
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("//"):
                continue
            if line.startswith("require ("):
                in_require_block = True
                continue
            if in_require_block and line == ")":
                in_require_block = False
                continue
            if line.startswith("require "):
                requires.append(line[len("require ") :].strip())
                continue
            if in_require_block:
                requires.append(line)

        for dep in requires:
            parts = dep.split()
            assert len(parts) >= 2, f"Invalid require entry: {dep!r}"
            version = parts[1]
            assert version.startswith("v"), f"Dependency version must be exact and start with v: {dep!r}"
            assert "-" not in version, f"Pseudo-versions are not allowed: {dep!r}"
            assert all(sym not in version for sym in ["*", ">", "<", "~"]), (
                f"Unpinned version syntax is not allowed: {dep!r}"
            )

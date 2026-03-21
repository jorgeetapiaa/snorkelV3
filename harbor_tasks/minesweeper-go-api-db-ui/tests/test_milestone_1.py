"""Tests for milestone 1. Run alone with: pytest tests/test_milestone_1.py"""

import sqlite3
from pathlib import Path

import httpx

from conftest import API_BASE, SERVER_BIN, _engine_path, _create_game


class TestMilestone1:
    """Milestone 1: Game engine + SQLite backend + API."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert _engine_path().exists(), "Expected /app/game_engine.go or /app/engine/game.go"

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

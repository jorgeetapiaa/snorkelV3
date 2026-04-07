"""Tests for milestone 1. Run alone with: pytest tests/test_m1.py"""

import json
import os
import random
import sqlite3
import subprocess
import time
from pathlib import Path

import httpx

from conftest import API_BASE, SERVER_PY, _create_game


class TestMilestone1:
    """Milestone 1: Game engine + SQLite backend + Flask API."""

    def test_server_entrypoint_exists(self) -> None:
        """Flask server entrypoint exists at /app/server.py."""
        assert SERVER_PY.exists(), f"Expected server entrypoint at {SERVER_PY}"

    def test_http_server(self, server) -> None:
        """Server entrypoint responds to /health."""
        assert SERVER_PY.exists()
        r = httpx.get(f"{API_BASE}/health", timeout=2.0)
        assert r.status_code == 200

    def test_create_game(self, server) -> None:
        """POST /games creates game and returns JSON with gameId."""
        r = httpx.post(f"{API_BASE}/games", timeout=4.0)
        assert r.status_code == 201
        assert "application/json" in r.headers.get("content-type", "").lower()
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
        assert "gameId" in data, "GET /games/:id must return gameId"
        assert "state" in data, "GET /games/:id must return state"
        assert isinstance(data["state"], str)
        assert data["state"] in ("active", "won", "lost")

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
        assert data["board"][8][8] >= 0, "first reveal must always be safe"

    def test_first_reveal_safety(self, server) -> None:
        """First reveal is always safe and cannot immediately lose."""
        for _ in range(20):
            game_id = _create_game()
            row = random.randint(0, 15)
            col = random.randint(0, 15)
            r = httpx.post(
                f"{API_BASE}/games/{game_id}/reveal",
                json={"row": row, "col": col},
                timeout=4.0,
            )
            assert r.status_code == 200
            data = r.json()
            assert data["board"][row][col] >= 0
            assert data["lost"] is False

    def test_zero_cascade_reveal(self, server) -> None:
        """Revealing a zero-adjacent cell cascades to more than one cell."""
        found_zero_with_cascade = False
        for _ in range(40):
            game_id = _create_game()
            row = random.randint(0, 15)
            col = random.randint(0, 15)
            r = httpx.post(
                f"{API_BASE}/games/{game_id}/reveal",
                json={"row": row, "col": col},
                timeout=4.0,
            )
            assert r.status_code == 200
            board = r.json()["board"]
            if board[row][col] != 0:
                continue
            revealed_cells = sum(1 for board_row in board for value in board_row if value >= 0)
            if revealed_cells > 1:
                found_zero_with_cascade = True
                break
        assert found_zero_with_cascade, "Expected at least one zero reveal to trigger cascade expansion"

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

    def test_404_missing_game_board(self, server) -> None:
        """GET /games/:gameId/board returns 404 JSON for missing game."""
        r = httpx.get(f"{API_BASE}/games/nonexistent-game-id/board", timeout=4.0)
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

    def test_custom_port_and_host_binding(self) -> None:
        """Server honors PORT and binds to host 0.0.0.0."""
        env = os.environ.copy()
        env["PORT"] = "5052"
        proc = subprocess.Popen(
            ["python3", str(SERVER_PY)],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            deadline = time.time() + 15
            ready = False
            while time.time() < deadline:
                try:
                    r = httpx.get("http://127.0.0.1:5052/health", timeout=1.5)
                    if r.status_code == 200:
                        ready = True
                        break
                except Exception:
                    pass
                time.sleep(0.2)
            assert ready, "Server did not start on custom PORT"

            server_path = Path("/app/server.py")
            assert server_path.exists(), "Expected server at /app/server.py"
            server_code = server_path.read_text(encoding="utf-8")
            assert "0.0.0.0" in server_code, "Server must bind to 0.0.0.0"
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

    def test_database_init_is_idempotent(self) -> None:
        """Starting the server multiple times keeps DB schema valid."""
        for port in ("5053", "5054"):
            env = os.environ.copy()
            env["PORT"] = port
            proc = subprocess.Popen(
                ["python3", str(SERVER_PY)],
                cwd="/app",
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                deadline = time.time() + 15
                while time.time() < deadline:
                    try:
                        r = httpx.get(f"http://127.0.0.1:{port}/health", timeout=1.5)
                        if r.status_code == 200:
                            break
                    except Exception:
                        pass
                    time.sleep(0.2)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()

        conn = sqlite3.connect("/app/data/games.db")
        try:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(games)").fetchall()}
            assert "id" in cols
            assert "state" in cols
        finally:
            conn.close()

    def test_engine_uses_exactly_40_mines(self) -> None:
        """Engine generates boards with exactly 40 mines."""
        proc = subprocess.run(
            [
                "python3",
                "-c",
                (
                    "import sys; sys.path.insert(0, '/app'); "
                    "from engine import create_game; "
                    "game = create_game(); "
                    "mines = sum(1 for row in game.board for cell in row if cell.mine); "
                    "import json; print(json.dumps({'mines': mines}))"
                ),
            ],
            cwd="/app",
            text=True,
            capture_output=True,
            timeout=8,
            check=True,
        )
        data = json.loads(proc.stdout.strip())
        assert data["mines"] == 40

    def test_engine_win_and_loss_rules(self) -> None:
        """Engine sets won/lost correctly for forced win and forced loss states."""
        proc = subprocess.run(
            [
                "python3",
                "-c",
                (
                    "import sys, json; sys.path.insert(0, '/app'); "
                    "from engine import create_game, reveal_cell, Cell; "
                    "win_game = create_game(); "
                    "for row in win_game.board:\n"
                    "    for cell in row:\n"
                    "        cell.mine = False; cell.adjacent = 0; cell.revealed = False; cell.flagged = False\n"
                    "win_game.first_reveal_done = True; "
                    "reveal_cell(win_game, 0, 0); "
                    "lose_game = create_game(); "
                    "lose_game.first_reveal_done = True; "
                    "mine_row = mine_col = -1\n"
                    "for r in range(len(lose_game.board)):\n"
                    "    for c in range(len(lose_game.board[r])):\n"
                    "        if lose_game.board[r][c].mine:\n"
                    "            mine_row, mine_col = r, c; break\n"
                    "    if mine_row != -1: break\n"
                    "reveal_cell(lose_game, mine_row, mine_col); "
                    "print(json.dumps({"
                    "'win': {'gameOver': win_game.game_over, 'won': win_game.won, 'lost': win_game.lost},"
                    "'lose': {'gameOver': lose_game.game_over, 'won': lose_game.won, 'lost': lose_game.lost}"
                    "}))"
                ),
            ],
            cwd="/app",
            text=True,
            capture_output=True,
            timeout=8,
            check=True,
        )
        data = json.loads(proc.stdout.strip())
        assert data["win"] == {"gameOver": True, "won": True, "lost": False}
        assert data["lose"] == {"gameOver": True, "won": False, "lost": True}

    def test_api_win_loss_state_consistency(self, server) -> None:
        """Game terminal state from reveal endpoint matches GET /games/:id state."""
        game_id = _create_game()
        board = httpx.get(f"{API_BASE}/games/{game_id}/board", timeout=4.0).json()["board"]
        hidden_cells = [(r, c) for r in range(16) for c in range(16) if board[r][c] == -1]

        final = None
        for row, col in hidden_cells:
            reveal = httpx.post(
                f"{API_BASE}/games/{game_id}/reveal",
                json={"row": row, "col": col},
                timeout=4.0,
            )
            if reveal.status_code != 200:
                continue
            data = reveal.json()
            if data.get("gameOver"):
                final = data
                break

        assert final is not None, "Expected game to reach terminal state"
        game_status = httpx.get(f"{API_BASE}/games/{game_id}", timeout=4.0)
        assert game_status.status_code == 200
        status_json = game_status.json()
        expected_state = "won" if final["won"] else "lost"
        assert status_json["state"] == expected_state

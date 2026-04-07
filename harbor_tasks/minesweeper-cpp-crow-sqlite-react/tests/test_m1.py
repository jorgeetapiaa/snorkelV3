"""Tests for milestone 1. Run alone with: pytest tests/test_m1.py"""

import json
import os
import random
import sqlite3
import subprocess
import time
from pathlib import Path

import httpx

from conftest import API_BASE, SERVER_BIN, _create_game


class TestMilestone1:
    """Milestone 1: Game engine + SQLite backend + API."""

    def test_server_entrypoint_exists(self) -> None:
        """Server binary exists at /app/server."""
        assert SERVER_BIN.exists(), f"Expected server binary at {SERVER_BIN}"

    def test_http_server(self, server) -> None:
        """Server binary responds to /health."""
        assert SERVER_BIN.exists()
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

    def test_makefile_builds_server(self) -> None:
        """Running make in /app produces the server binary."""
        makefile = Path("/app/Makefile")
        assert makefile.exists(), "Expected Makefile at /app/Makefile"
        proc = subprocess.run(
            ["make", "server"],
            cwd="/app",
            text=True,
            capture_output=True,
            timeout=120,
        )
        assert proc.returncode == 0, f"make server failed: {proc.stderr}"
        assert SERVER_BIN.exists(), "make must produce /app/server"

    def test_default_port_5000(self) -> None:
        """Server defaults to port 5000 when PORT is not set."""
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
            deadline = time.time() + 15
            ready = False
            while time.time() < deadline:
                try:
                    r = httpx.get("http://127.0.0.1:5000/health", timeout=1.5)
                    if r.status_code == 200:
                        ready = True
                        break
                except Exception:
                    pass
                time.sleep(0.2)
            assert ready, "Server did not start on default port 5000"
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

    def test_custom_port_and_host_binding(self) -> None:
        """Server honors PORT and binds to host 0.0.0.0."""
        env = os.environ.copy()
        env["PORT"] = "5052"
        proc = subprocess.Popen(
            [str(SERVER_BIN)],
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

            src_files = list(Path("/app/src").glob("*.cpp"))
            found_binding = False
            for src in src_files:
                content = src.read_text(encoding="utf-8")
                if "0.0.0.0" in content:
                    found_binding = True
                    break
            assert found_binding, "Server source must bind to 0.0.0.0"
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
                [str(SERVER_BIN)],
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
        test_code = r'''
#include "engine.hpp"
#include <iostream>
int main() {
    auto& game = createGame();
    int mines = 0;
    for (auto& row : game.board)
        for (auto& cell : row)
            if (cell.mine) mines++;
    std::cout << "{\"mines\":" << mines << "}" << std::endl;
    return 0;
}
'''
        Path("/tmp/test_mines.cpp").write_text(test_code)
        compile = subprocess.run(
            [
                "g++", "-std=c++17",
                "-I/usr/local/include", "-I/app/src",
                "-o", "/tmp/test_mines",
                "/tmp/test_mines.cpp", "/app/src/engine.cpp",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert compile.returncode == 0, f"Compilation failed: {compile.stderr}"
        proc = subprocess.run(
            ["/tmp/test_mines"],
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
        test_code = r'''
#include "engine.hpp"
#include <iostream>
int main() {
    auto& winGame = createGame();
    for (auto& row : winGame.board)
        for (auto& cell : row) {
            cell.mine = false;
            cell.adjacent = 0;
            cell.revealed = false;
            cell.flagged = false;
        }
    winGame.firstRevealDone = true;
    revealCell(winGame, 0, 0);

    auto& loseGame = createGame();
    loseGame.firstRevealDone = true;
    int mineRow = -1, mineCol = -1;
    for (int r = 0; r < BOARD_SIZE && mineRow == -1; r++)
        for (int c = 0; c < BOARD_SIZE && mineRow == -1; c++)
            if (loseGame.board[r][c].mine) { mineRow = r; mineCol = c; }
    revealCell(loseGame, mineRow, mineCol);

    std::cout << "{\"win\":{\"gameOver\":"
              << (winGame.gameOver ? "true" : "false")
              << ",\"won\":" << (winGame.won ? "true" : "false")
              << ",\"lost\":" << (winGame.lost ? "true" : "false")
              << "},\"lose\":{\"gameOver\":"
              << (loseGame.gameOver ? "true" : "false")
              << ",\"won\":" << (loseGame.won ? "true" : "false")
              << ",\"lost\":" << (loseGame.lost ? "true" : "false")
              << "}}" << std::endl;
    return 0;
}
'''
        Path("/tmp/test_winloss.cpp").write_text(test_code)
        compile = subprocess.run(
            [
                "g++", "-std=c++17",
                "-I/usr/local/include", "-I/app/src",
                "-o", "/tmp/test_winloss",
                "/tmp/test_winloss.cpp", "/app/src/engine.cpp",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert compile.returncode == 0, f"Compilation failed: {compile.stderr}"
        proc = subprocess.run(
            ["/tmp/test_winloss"],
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

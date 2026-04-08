"""Shared fixtures and helpers for Battleship milestone tests."""

import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

API_BASE = "http://127.0.0.1:5000"
UI_BASE = "http://127.0.0.1:3000"
SERVER_FILE = Path("/app/server.py")
CLI_FILE = Path("/app/game-cli.js")
UI_APP = Path("/app/ui/src/App.tsx")
UI_GRID_CELL = Path("/app/ui/src/components/GridCell.tsx")
UI_DIST_INDEX = Path("/app/ui/dist/index.html")

GAMES_DB = Path("/app/data/games.db")


def _init_games_db_schema() -> None:
    """Create /app/data/games.db and required tables if missing (matches task schema)."""
    GAMES_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(GAMES_DB))
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS players (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS games (
                id TEXT PRIMARY KEY,
                player1_id TEXT NOT NULL,
                player2_id TEXT,
                state TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS shots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id TEXT NOT NULL,
                shooter_id TEXT NOT NULL,
                row INTEGER NOT NULL,
                col INTEGER NOT NULL,
                result TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS scores (
                player_id TEXT PRIMARY KEY,
                wins INTEGER NOT NULL DEFAULT 0,
                total_games INTEGER NOT NULL DEFAULT 0
            );
        """)
        conn.commit()
    finally:
        conn.close()


def _seed_engine_game(game_id: str, player1_id: str, player2_id: str, *, state: str = "active") -> None:
    """Insert two registered players and a games row so place_ships can run per task rules."""
    _init_games_db_schema()
    conn = sqlite3.connect(str(GAMES_DB))
    try:
        conn.execute("INSERT OR REPLACE INTO players (id, name) VALUES (?, ?)", (player1_id, player1_id))
        conn.execute("INSERT OR REPLACE INTO players (id, name) VALUES (?, ?)", (player2_id, player2_id))
        conn.execute(
            "INSERT OR REPLACE INTO games (id, player1_id, player2_id, state) VALUES (?, ?, ?, ?)",
            (game_id, player1_id, player2_id, state),
        )
        conn.commit()
    finally:
        conn.close()


def _engine_path() -> Path:
    p1 = Path("/app/game_engine.py")
    p2 = Path("/app/src/game_engine.py")
    return p1 if p1.exists() else p2


def _engine_game_id(create_game_result: dict) -> str:
    """create_game must return {\"id\": \"...\"} per task spec (not gameId only)."""
    assert isinstance(create_game_result, dict), "create_game must return a dict"
    assert "id" in create_game_result and create_game_result["id"], (
        'create_game must return {"id": "<non-empty string>"}'
    )
    return str(create_game_result["id"])


def _wait_for_server(base_url: str, timeout_sec: float = 8.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/health", timeout=1.0)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


def _wait_for_http(url: str, timeout_sec: float = 15.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=1.5)
            if r.status_code < 500:
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


@pytest.fixture(scope="module")
def server():
    """Start the Django HTTP server for all tests."""
    if not SERVER_FILE.exists():
        pytest.fail(f"Expected server file not found: {SERVER_FILE}")
    env = os.environ.copy()
    env["PORT"] = "5000"
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_FILE)],
        cwd="/app",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if not _wait_for_server(API_BASE):
        stderr = proc.stderr.read() if proc.stderr else ""
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            pass
        pytest.fail(f"Server did not become ready on {API_BASE}. stderr: {stderr}")
    yield proc
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


@pytest.fixture(scope="module")
def ui_server():
    """Serve built React UI at port 3000 for browser checks."""
    if not UI_DIST_INDEX.exists():
        pytest.fail(f"Expected built React UI file missing: {UI_DIST_INDEX}")
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", "3000", "--directory", "/app/ui/dist"],
        cwd="/app",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if not _wait_for_http(UI_BASE):
        stderr = proc.stderr.read() if proc.stderr else ""
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            pass
        pytest.fail(f"UI did not become ready on {UI_BASE}. stderr: {stderr}")
    yield proc
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _register_player(base_url: str, name: str) -> str:
    response = httpx.post(f"{base_url}/register", json={"name": name}, timeout=4.0)
    assert response.status_code == 201, f"POST /register must return 201, got {response.status_code}: {response.text}"
    payload = response.json()
    assert "playerId" in payload
    assert payload.get("name") == name
    return payload["playerId"]


def _fleet_p1() -> list[dict]:
    return [
        {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
        {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
        {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
        {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
    ]


def _fleet_p2() -> list[dict]:
    return [
        {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
        {"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
        {"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
        {"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
        {"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
    ]


def _run_cli(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        ["node", str(CLI_FILE), *args],
        cwd="/app",
        env=merged,
        text=True,
        capture_output=True,
        timeout=60,
    )

"""Shared fixtures and helpers for Minesweeper milestone tests."""

import os
import subprocess
import time
from pathlib import Path

import httpx
import pytest

API_BASE = "http://127.0.0.1:5000"
SERVER_BIN = Path("/app/server")
TUI_BIN = Path("/app/game-tui")


def _engine_path() -> Path:
    """Return path to Go game engine (engine/game.go or game_engine.go)."""
    for p in [Path("/app/engine/game.go"), Path("/app/game_engine.go")]:
        if p.exists():
            return p
    return Path("/app/engine/game.go")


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


@pytest.fixture(scope="module")
def server():
    """Start the Go HTTP server for all tests."""
    if not SERVER_BIN.exists():
        pytest.fail(f"Expected server binary not found: {SERVER_BIN}")
    env = os.environ.copy()
    env["PORT"] = "5000"
    proc = subprocess.Popen(
        [str(SERVER_BIN)],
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


def _create_game(base_url: str = API_BASE) -> str:
    """Create a game and return gameId."""
    r = httpx.post(f"{base_url}/games", timeout=4.0)
    assert r.status_code == 201, f"POST /games must return 201, got {r.status_code}: {r.text}"
    data = r.json()
    assert "gameId" in data
    return data["gameId"]

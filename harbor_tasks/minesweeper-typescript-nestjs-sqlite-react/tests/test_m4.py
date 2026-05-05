"""Tests for milestone 4. Run alone with: pytest tests/test_m4.py"""

import json
import os
import sqlite3
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pytest

from common_minesweeper import DEMO_JS, ledger_text

GAMES_DB = Path("/app/data/games.db")
ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def publish_milestone4_report() -> None:
    """Print milestone 4 configuration and ledger summary."""
    print("\nminesweeper_m4 phase=demo_player")
    yield
    print("\nminesweeper_m4_ledger")
    print(ledger_text(ROWS))


def _assert_demo_game_id_persisted(game_id: str, expected_outcome: str) -> None:
    """demo_result gameId must refer to a real row with matching terminal state."""
    assert GAMES_DB.exists(), "Expected /app/data/games.db for persisted games"
    conn = sqlite3.connect(str(GAMES_DB))
    try:
        row = conn.execute("SELECT state FROM games WHERE id = ?", (game_id,)).fetchone()
        assert row is not None, "demo gameId must exist in SQLite games table"
        assert row[0] == expected_outcome, f"games.state must match demo outcome; got {row[0]!r}"
    finally:
        conn.close()


def _run_demo(extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Run node /app/demo.js and return the result."""
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["node", str(DEMO_JS)],
        cwd="/app",
        env=env,
        text=True,
        capture_output=True,
        timeout=90,
    )


class _SpyMinesweeperApi:
    """Minimal API server that records demo traffic for anti-cheat validation."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._make_handler())
        self.base_url = f"http://127.0.0.1:{self._server.server_port}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> "_SpyMinesweeperApi":
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=3)

    def _record(self, method: str, path: str, body: Any | None = None) -> None:
        self.calls.append({"method": method, "path": path, "body": body})

    def _make_handler(self) -> type[BaseHTTPRequestHandler]:
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def _json_response(self, status: int, payload: dict[str, Any]) -> None:
                body = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _read_json_body(self) -> Any | None:
                length = int(self.headers.get("content-length", "0"))
                if length == 0:
                    return None
                raw = self.rfile.read(length)
                try:
                    return json.loads(raw.decode())
                except json.JSONDecodeError:
                    return raw.decode()

            def do_GET(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                owner._record("GET", path)
                if path == "/health":
                    self._json_response(200, {"ok": True})
                elif path == "/games/api-spy-game":
                    self._json_response(200, {"gameId": "api-spy-game", "state": "active"})
                elif path == "/games/api-spy-game/board":
                    self._json_response(
                        200,
                        {"board": [[-1 for _ in range(16)] for _ in range(16)]},
                    )
                else:
                    self._json_response(404, {"error": "not found"})

            def do_POST(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                body = self._read_json_body()
                owner._record("POST", path, body)
                if path == "/games":
                    self._json_response(201, {"gameId": "api-spy-game"})
                elif path == "/games/api-spy-game/reveal":
                    board = [[-1 for _ in range(16)] for _ in range(16)]
                    row = body.get("row", 0) if isinstance(body, dict) else 0
                    col = body.get("col", 0) if isinstance(body, dict) else 0
                    if (
                        isinstance(row, int)
                        and isinstance(col, int)
                        and 0 <= row < 16
                        and 0 <= col < 16
                    ):
                        board[row][col] = 0
                    self._json_response(
                        200,
                        {
                            "board": board,
                            "gameOver": True,
                            "won": False,
                            "lost": True,
                        },
                    )
                elif path == "/games/api-spy-game/flag":
                    self._json_response(
                        200,
                        {
                            "board": [[-1 for _ in range(16)] for _ in range(16)],
                            "gameOver": False,
                            "won": False,
                            "lost": False,
                        },
                    )
                else:
                    self._json_response(404, {"error": "not found"})

            def log_message(self, format: str, *args: object) -> None:
                return

        return Handler


class TestMilestone4:
    """Milestone 4: Automated demo player."""

    def test_demo_script_exists(self) -> None:
        """Demo entrypoint exists at /app/demo.js."""
        assert DEMO_JS.exists(), f"Expected demo script at {DEMO_JS}"

    def test_demo_result_exists(self, server) -> None:
        """node /app/demo.js exits 0 and creates /app/output/demo_result.json."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0, f"demo.js must exit 0. stderr: {proc.stderr!r}"
        assert result_path.exists(), "demo_result.json must be created"

    def test_demo_result_structure(self, server) -> None:
        """demo_result.json has gameId, outcome, moves with valid values."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0, f"demo.js failed: {proc.stderr!r}"
        assert result_path.exists()
        data = json.loads(result_path.read_text())
        assert "gameId" in data, "demo_result must include gameId"
        assert "outcome" in data, "demo_result must include outcome"
        assert "moves" in data, "demo_result must include moves"
        assert data["outcome"] in ("won", "lost"), (
            f"outcome must be won or lost, got {data['outcome']}"
        )
        assert isinstance(data["moves"], int), "moves must be integer"
        assert data["moves"] > 0, "moves must be positive"
        _assert_demo_game_id_persisted(data["gameId"], data["outcome"])

    def test_demo_uses_configured_api_for_gameplay(self) -> None:
        """Demo honors API_BASE_URL and performs game creation plus move calls via HTTP."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()

        with _SpyMinesweeperApi() as api:
            proc = _run_demo({"API_BASE_URL": api.base_url})

        assert proc.returncode == 0, (
            f"demo.js failed against configured API: {proc.stderr!r}"
        )
        assert result_path.exists()
        data = json.loads(result_path.read_text())
        assert data["gameId"] == "api-spy-game"
        assert data["outcome"] == "lost"
        assert data["moves"] >= 1
        post_paths = [
            call["path"]
            for call in api.calls
            if call["method"] == "POST"
        ]
        assert "/games" in post_paths, "demo must create the game via POST /games"
        assert "/games/api-spy-game/reveal" in post_paths, (
            "demo must play at least one move via the reveal API"
        )

    def test_demo_completes_game(self, server) -> None:
        """Demo runs a full game and writes valid outcome."""
        result_path = Path("/app/output/demo_result.json")
        if result_path.exists():
            result_path.unlink()
        proc = _run_demo()
        assert proc.returncode == 0
        assert result_path.exists()
        data = json.loads(result_path.read_text())
        assert data["outcome"] in ("won", "lost")
        assert len(data["gameId"]) > 0
        assert data["moves"] >= 1
        _assert_demo_game_id_persisted(data["gameId"], data["outcome"])

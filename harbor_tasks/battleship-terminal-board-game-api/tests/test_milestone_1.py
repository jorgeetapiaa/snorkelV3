"""Tests for milestone 1. Run alone with: pytest tests/test_milestone_1.py"""

import os
import subprocess
import time
from pathlib import Path

import httpx


class TestMilestone1:
    """Milestone 1: board module + API skeleton with JSON responses."""

    _server_proc: subprocess.Popen[str] | None = None

    @staticmethod
    def _engine_path() -> Path:
        p1 = Path("/app/game-engine.js")
        p2 = Path("/app/src/game-engine.js")
        if p1.exists():
            return p1
        return p2

    @classmethod
    def _start_server(cls) -> None:
        if cls._server_proc is not None:
            return
        cls._server_proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env={**os.environ, "PORT": "3000"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(30):
            try:
                r = httpx.get("http://localhost:3000/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except Exception:
                pass
            time.sleep(0.2)
        cls._stop_server()
        raise AssertionError("server.js did not become ready on /health")

    @classmethod
    def _stop_server(cls) -> None:
        if cls._server_proc is None:
            return
        cls._server_proc.terminate()
        try:
            cls._server_proc.wait(timeout=2)
        except Exception:
            cls._server_proc.kill()
        cls._server_proc = None

    @classmethod
    def teardown_class(cls) -> None:
        cls._stop_server()

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert self._engine_path().exists(), (
            "Expected /app/game-engine.js or /app/src/game-engine.js"
        )

    def test_game_engine_exports_and_smoke_flow(self) -> None:
        """Engine exports direct createGame/placeShips/fireShot and runs a basic flow."""
        assert self._engine_path().exists(), "Game engine file not found"
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch { engine = require('/app/src/game-engine.js'); }
        if (typeof engine.createGame !== 'function') throw new Error('Missing direct export createGame');
        if (typeof engine.placeShips !== 'function') throw new Error('Missing direct export placeShips');
        if (typeof engine.fireShot !== 'function') throw new Error('Missing direct export fireShot');
        const createGame = engine.createGame;
        const placeShips = engine.placeShips;
        const fireShot = engine.fireShot;
        const g = createGame();
        const gameId = (typeof g === 'string') ? g : (g.id || g.gameId);
        if (!gameId) throw new Error('createGame returned no game id');
        const p1 = [
          {row:0,col:0,length:5,orientation:'horizontal'},
          {row:2,col:0,length:4,orientation:'horizontal'},
          {row:4,col:0,length:3,orientation:'horizontal'},
          {row:6,col:0,length:3,orientation:'horizontal'},
          {row:8,col:0,length:2,orientation:'horizontal'}
        ];
        const p2 = [
          {row:0,col:6,length:5,orientation:'vertical'},
          {row:1,col:8,length:4,orientation:'vertical'},
          {row:6,col:6,length:3,orientation:'vertical'},
          {row:6,col:8,length:3,orientation:'vertical'},
          {row:8,col:1,length:2,orientation:'horizontal'}
        ];
        placeShips(gameId, 'p1', p1);
        placeShips(gameId, 'p2', p2);
        const shot = fireShot(gameId, 0, 0);
        if (!shot || typeof shot !== 'object') throw new Error('fireShot must return an object');
        const result = shot.result;
        if (!['hit','miss','sink'].includes(result)) throw new Error('Bad result: ' + JSON.stringify(shot));
        if (!Object.prototype.hasOwnProperty.call(shot, 'gameOver')) throw new Error('Missing gameOver in fireShot response');
        if (!Object.prototype.hasOwnProperty.call(shot, 'winner')) throw new Error('Missing winner in fireShot response');
        if (typeof shot.gameOver !== 'boolean') throw new Error('gameOver must be boolean');
        if (!(shot.winner === null || typeof shot.winner === 'string')) throw new Error('winner must be null or string');
        console.log('OK');
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=12,
            check=False,
        )
        assert proc.returncode == 0, f"engine script failed: {proc.stderr}"
        assert "OK" in proc.stdout

    def test_engine_accepts_arbitrary_player_ids(self) -> None:
        """Engine accepts arbitrary string player IDs; first two placeShips callers are the two sides."""
        assert self._engine_path().exists(), "Game engine file not found"
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch { engine = require('/app/src/game-engine.js'); }
        const g = engine.createGame();
        const gameId = typeof g === 'string' ? g : (g.id || g.gameId);
        if (!gameId) throw new Error('createGame returned no game id');
        const fleet1 = [
          {row:0,col:0,length:5,orientation:'horizontal'},
          {row:2,col:0,length:4,orientation:'horizontal'},
          {row:4,col:0,length:3,orientation:'horizontal'},
          {row:6,col:0,length:3,orientation:'horizontal'},
          {row:8,col:0,length:2,orientation:'horizontal'}
        ];
        const fleet2 = [
          {row:0,col:6,length:5,orientation:'vertical'},
          {row:1,col:8,length:4,orientation:'vertical'},
          {row:6,col:6,length:3,orientation:'vertical'},
          {row:6,col:8,length:3,orientation:'vertical'},
          {row:8,col:1,length:2,orientation:'horizontal'}
        ];
        engine.placeShips(gameId, 'alice', fleet1);
        engine.placeShips(gameId, 'bob', fleet2);
        const shot = engine.fireShot(gameId, 0, 0);
        if (!shot || typeof shot !== 'object') throw new Error('fireShot must return an object');
        if (!['hit','miss','sink'].includes(shot.result)) throw new Error('Bad result: ' + JSON.stringify(shot));
        console.log('OK');
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=12,
            check=False,
        )
        assert proc.returncode == 0, f"engine arbitrary-ID script failed: {proc.stderr}"
        assert "OK" in proc.stdout

    def test_api_skeleton_endpoints(self) -> None:
        """Server exposes health/register/create/join/get-game endpoints with JSON responses."""
        self._start_server()
        base = "http://localhost:3000"

        h = httpx.get(f"{base}/health", timeout=2.0)
        assert h.status_code == 200
        assert "application/json" in h.headers.get("content-type", "").lower()

        r1 = httpx.post(f"{base}/register", json={"name": "M1-Alice"}, timeout=3.0)
        assert r1.status_code == 201, (
            f"POST /register must return 201, got {r1.status_code}"
        )
        assert "application/json" in r1.headers.get("content-type", "").lower()
        r1_payload = r1.json()
        p1 = r1_payload.get("playerId")
        assert p1, f"register response missing playerId: {r1.text}"
        assert r1_payload.get("name") == "M1-Alice", (
            f"register response must include name: {r1_payload}"
        )

        r2 = httpx.post(f"{base}/register", json={"name": "M1-Bob"}, timeout=3.0)
        assert r2.status_code == 201, (
            f"POST /register must return 201, got {r2.status_code}"
        )
        assert "application/json" in r2.headers.get("content-type", "").lower()
        r2_payload = r2.json()
        p2 = r2_payload.get("playerId")
        assert p2
        assert r2_payload.get("name") == "M1-Bob", (
            f"register response must include name: {r2_payload}"
        )

        game = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=3.0)
        assert game.status_code == 201, f"POST /games must return 201, got {game.status_code}"
        assert "application/json" in game.headers.get("content-type", "").lower()
        game_payload = game.json()
        game_id = game_payload.get("gameId")
        assert game_id
        assert game_payload.get("playerId") == p1, (
            f"POST /games must echo creator playerId: {game_payload}"
        )
        assert game_payload.get("status") == "waiting", (
            f"POST /games must return status=waiting: {game_payload}"
        )

        join = httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=3.0)
        assert join.status_code == 200, f"POST /join must return 200, got {join.status_code}"
        assert "application/json" in join.headers.get("content-type", "").lower()
        join_payload = join.json()
        assert join_payload.get("gameId") == game_id, (
            f"POST /join must return same gameId: {join_payload}"
        )
        assert join_payload.get("status") == "active", (
            f"POST /join must return status=active: {join_payload}"
        )

        state = httpx.get(f"{base}/games/{game_id}", timeout=3.0)
        assert state.status_code == 200
        assert "application/json" in state.headers.get("content-type", "").lower()
        payload = state.json()
        for key in ("gameId", "status", "player1Id", "player2Id"):
            assert key in payload, f"GET /games/:id missing {key}: {payload}"
        assert payload.get("player1Id") == p1, (
            f"Creator must be player 1 in game state: {payload}"
        )
        assert payload.get("player2Id") == p2, (
            f"Joined player must be player 2 in game state: {payload}"
        )

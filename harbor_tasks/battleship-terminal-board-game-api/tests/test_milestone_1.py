"""Tests for milestone 1. Run alone with: pytest tests/test_milestone_1.py"""

import subprocess
from pathlib import Path


class TestMilestone1:
    """Milestone 1: Set up basic Battleship game engine (sessions, board, turns, hit/miss/sink)."""

    @staticmethod
    def _engine_path() -> Path:
        p1 = Path("/app/game-engine.js")
        p2 = Path("/app/src/game-engine.js")
        if p1.exists():
            return p1
        return p2

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert self._engine_path().exists(), (
            "Expected /app/game-engine.js or /app/src/game-engine.js"
        )

    def test_game_engine_exports_and_smoke_flow(self) -> None:
        """Engine exports createGame/placeShips/fireShot and runs a basic flow."""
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

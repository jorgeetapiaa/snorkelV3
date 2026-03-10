"""Tests for milestone 1. Run this file alone to verify only milestone 1: pytest tests/test_m1.py"""

import subprocess
from pathlib import Path


class TestMilestone1:
    """Tests for milestone 1: Set up basic Battleship game engine (sessions, board, turns, hit/miss/sink)."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine module exists at /app/game-engine.js or /app/src/game-engine.js."""
        p1 = Path("/app/game-engine.js")
        p2 = Path("/app/src/game-engine.js")
        assert p1.exists() or p2.exists(), (
            "Expected game engine at /app/game-engine.js or /app/src/game-engine.js; neither found"
        )

    def test_game_engine_create_place_fire(self) -> None:
        """Engine can create a game, place ships for both players, and process a shot returning hit/miss/sink."""
        engine_path = Path("/app/game-engine.js")
        if not engine_path.exists():
            engine_path = Path("/app/src/game-engine.js")
        assert engine_path.exists(), "Game engine file not found"

        # Run a small Node script that requires the engine and enforces the exact export contract.
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
        const api = (engine && typeof engine.default === 'object') ? engine.default : engine;
        const keys = Object.keys(api).sort();
        const expected = ['createGame', 'fireShot', 'placeShips'];
        if (JSON.stringify(keys) !== JSON.stringify(expected)) {
            throw new Error('Engine must export exactly createGame/placeShips/fireShot. Got keys: ' + JSON.stringify(keys));
        }
        for (const fnName of expected) {
            if (typeof api[fnName] !== 'function') {
                throw new Error(fnName + ' must be a function export');
            }
        }
        const gameId = api.createGame.call(api);
        if (typeof gameId !== 'string' && typeof gameId !== 'number') {
            throw new Error('createGame must return a game id (string/number), got: ' + JSON.stringify(gameId));
        }
        const placeShips = api.placeShips;
        const placements1 = [
            { row: 0, col: 0, length: 5, orientation: 'horizontal' },
            { row: 2, col: 0, length: 4, orientation: 'horizontal' },
            { row: 4, col: 0, length: 3, orientation: 'horizontal' },
            { row: 6, col: 0, length: 3, orientation: 'horizontal' },
            { row: 8, col: 0, length: 2, orientation: 'horizontal' }
        ];
        const placements2 = [
            { row: 0, col: 6, length: 5, orientation: 'vertical' },
            { row: 6, col: 6, length: 4, orientation: 'vertical' },
            { row: 0, col: 8, length: 3, orientation: 'vertical' },
            { row: 4, col: 8, length: 3, orientation: 'vertical' },
            { row: 8, col: 8, length: 2, orientation: 'vertical' }
        ];
        placeShips.call(api, gameId, 'p1', placements1);
        placeShips.call(api, gameId, 'p2', placements2);
        const result = api.fireShot.call(api, gameId, 0, 0);
        const res = (result && (result.result || result.result === 'miss')) ? result.result : result;
        if (res !== 'hit' && res !== 'miss' && res !== 'sink') throw new Error('Expected hit|miss|sink, got ' + JSON.stringify(result));
        console.log('OK');
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"Engine script failed: stdout={proc.stdout!r} stderr={proc.stderr!r}"
            )
        assert "OK" in proc.stdout, "Engine did not complete create/place/fire successfully"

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

    def test_game_engine_exports_required_functions(self) -> None:
        """Engine must export exactly createGame, placeShips, and fireShot (per instruction)."""
        engine_path = Path("/app/game-engine.js")
        if not engine_path.exists():
            engine_path = Path("/app/src/game-engine.js")
        assert engine_path.exists(), "Game engine file not found"

        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
        const mod = engine.default || engine;
        const createGame = engine.createGame || mod.createGame;
        const placeShips = engine.placeShips || mod.placeShips;
        const fireShot = engine.fireShot || mod.fireShot;
        if (!createGame) throw new Error('Engine must export createGame');
        if (!placeShips) throw new Error('Engine must export placeShips');
        if (!fireShot) throw new Error('Engine must export fireShot');
        console.log('OK');
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert proc.returncode == 0, (
            f"Engine must export createGame, placeShips, fireShot: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

    def test_game_engine_create_place_fire(self) -> None:
        """Engine can create a game, place ships for both players, and process a shot returning hit/miss/sink."""
        engine_path = Path("/app/game-engine.js")
        if not engine_path.exists():
            engine_path = Path("/app/src/game-engine.js")
        assert engine_path.exists(), "Game engine file not found"

        # Run a small Node script that requires the engine and calls createGame, placeShips, fireShot
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
        const createGame = engine.createGame || (engine.default && engine.default.createGame);
        if (!createGame) throw new Error('createGame not found');
        const game = createGame.call(engine.default || engine);
        const gameId = game && (game.id || game.gameId) || game;
        const placeShips = engine.placeShips || (engine.default && engine.default.placeShips);
        if (!placeShips) throw new Error('placeShips not found');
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
        placeShips.call(engine.default || engine, gameId, 'p1', placements1);
        placeShips.call(engine.default || engine, gameId, 'p2', placements2);
        const fireShot = engine.fireShot || (engine.default && engine.default.fireShot);
        if (!fireShot) throw new Error('fireShot not found');
        const result = fireShot.call(engine.default || engine, gameId, 0, 0);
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

    def test_game_engine_rejects_overlap(self) -> None:
        """Engine rejects placements that overlap (per instruction: reject placements that overlap)."""
        engine_path = Path("/app/game-engine.js")
        if not engine_path.exists():
            engine_path = Path("/app/src/game-engine.js")
        assert engine_path.exists(), "Game engine file not found"

        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
        const createGame = engine.createGame || (engine.default && engine.default.createGame);
        const placeShips = engine.placeShips || (engine.default && engine.default.placeShips);
        const game = createGame.call(engine.default || engine);
        const gameId = game && (game.id || game.gameId) || game;
        const overlapping = [
            { row: 0, col: 0, length: 5, orientation: 'horizontal' },
            { row: 0, col: 0, length: 4, orientation: 'horizontal' },
            { row: 4, col: 0, length: 3, orientation: 'horizontal' },
            { row: 6, col: 0, length: 3, orientation: 'horizontal' },
            { row: 8, col: 0, length: 2, orientation: 'horizontal' }
        ];
        try {
            placeShips.call(engine.default || engine, gameId, 'p1', overlapping);
            throw new Error('Engine must reject overlapping placements');
        } catch (e) {
            if (e.message === 'Engine must reject overlapping placements') throw e;
            console.log('OK');
        }
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert proc.returncode == 0, (
            f"Engine must reject overlapping placements: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

    def test_game_engine_rejects_adjacent(self) -> None:
        """Engine rejects placements that touch another ship including diagonally (per instruction)."""
        engine_path = Path("/app/game-engine.js")
        if not engine_path.exists():
            engine_path = Path("/app/src/game-engine.js")
        assert engine_path.exists(), "Game engine file not found"

        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
        const createGame = engine.createGame || (engine.default && engine.default.createGame);
        const placeShips = engine.placeShips || (engine.default && engine.default.placeShips);
        const game = createGame.call(engine.default || engine);
        const gameId = game && (game.id || game.gameId) || game;
        const adjacent = [
            { row: 0, col: 0, length: 5, orientation: 'horizontal' },
            { row: 0, col: 5, length: 4, orientation: 'horizontal' },
            { row: 2, col: 0, length: 3, orientation: 'horizontal' },
            { row: 4, col: 0, length: 3, orientation: 'horizontal' },
            { row: 6, col: 0, length: 2, orientation: 'horizontal' }
        ];
        try {
            placeShips.call(engine.default || engine, gameId, 'p1', adjacent);
            throw new Error('Engine must reject adjacent placements');
        } catch (e) {
            if (e.message === 'Engine must reject adjacent placements') throw e;
            console.log('OK');
        }
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert proc.returncode == 0, (
            f"Engine must reject adjacent placements: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

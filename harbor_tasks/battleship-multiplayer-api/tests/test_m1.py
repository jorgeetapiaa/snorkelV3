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

    def test_game_engine_fire_shot_returns_game_over_and_winner(self) -> None:
        """Engine fireShot returns gameOver and winner when the game ends (per instruction)."""
        engine_path = Path("/app/game-engine.js")
        if not engine_path.exists():
            engine_path = Path("/app/src/game-engine.js")
        assert engine_path.exists(), "Game engine file not found"

        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
        const createGame = engine.createGame || (engine.default && engine.default.createGame);
        const placeShips = engine.placeShips || (engine.default && engine.default.placeShips);
        const fireShot = engine.fireShot || (engine.default && engine.default.fireShot);
        const game = createGame.call(engine.default || engine);
        const gameId = game && (game.id || game.gameId) || game;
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
        const p2Cells = [
            [0,6],[1,6],[2,6],[3,6],[4,6],[6,6],[7,6],[8,6],[9,6],
            [0,8],[1,8],[2,8],[4,8],[5,8],[6,8],[8,8],[9,8]
        ];
        const p1CellsForP2 = [
            [0,5],[0,7],[0,9],[1,0],[1,1],[1,2],[1,3],[1,4],[1,5],[1,6],[1,7],[1,8],[1,9],
            [2,4],[2,5],[2,6],[2,7]
        ];
        let lastResult = null;
        for (let i = 0; i < p2Cells.length; i++) {
            const [r, c] = p2Cells[i];
            lastResult = fireShot.call(engine.default || engine, gameId, r, c);
            if (lastResult.gameOver) break;
            const [r2, c2] = p1CellsForP2[i];
            fireShot.call(engine.default || engine, gameId, r2, c2);
        }
        if (!lastResult || !lastResult.gameOver) throw new Error('Expected gameOver on final sink');
        if (lastResult.winner !== 'p1') throw new Error('Expected winner p1, got ' + lastResult.winner);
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
            f"Engine fireShot must return gameOver and winner: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

    def test_game_engine_rejects_wrong_ship_length(self) -> None:
        """Engine rejects placements with wrong ship length (standard fleet: 5,4,3,3,2)."""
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
        const wrongLength = [
            { row: 0, col: 0, length: 5, orientation: 'horizontal' },
            { row: 2, col: 0, length: 4, orientation: 'horizontal' },
            { row: 4, col: 0, length: 4, orientation: 'horizontal' },
            { row: 6, col: 0, length: 3, orientation: 'horizontal' },
            { row: 8, col: 0, length: 2, orientation: 'horizontal' }
        ];
        try {
            placeShips.call(engine.default || engine, gameId, 'p1', wrongLength);
            throw new Error('Engine must reject wrong ship length');
        } catch (e) {
            if (e.message === 'Engine must reject wrong ship length') throw e;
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
            f"Engine must reject wrong ship length: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

    def test_game_engine_rejects_duplicate_or_wrong_order_lengths(self) -> None:
        """Engine rejects placements with duplicate or wrong-order fleet (must be 5,4,3,3,2)."""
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
        const duplicateLengths = [
            { row: 0, col: 0, length: 5, orientation: 'horizontal' },
            { row: 2, col: 0, length: 5, orientation: 'horizontal' },
            { row: 4, col: 0, length: 3, orientation: 'horizontal' },
            { row: 6, col: 0, length: 3, orientation: 'horizontal' },
            { row: 8, col: 0, length: 2, orientation: 'horizontal' }
        ];
        try {
            placeShips.call(engine.default || engine, gameId, 'p1', duplicateLengths);
            throw new Error('Engine must reject duplicate/wrong fleet lengths');
        } catch (e) {
            if (e.message === 'Engine must reject duplicate/wrong fleet lengths') throw e;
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
            f"Engine must reject duplicate/wrong fleet lengths: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

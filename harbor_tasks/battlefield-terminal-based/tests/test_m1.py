"""Tests for milestone 1. Run this file alone to verify only milestone 1."""

import subprocess
from pathlib import Path


class TestMilestone1:
    """Milestone 1: engine, board, placement rules, and shot outcomes."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine module exists at /app/game-engine.js or /app/src/game-engine.js."""
        p1 = Path("/app/game-engine.js")
        p2 = Path("/app/src/game-engine.js")
        assert p1.exists() or p2.exists(), (
            "Expected game engine at /app/game-engine.js or /app/src/game-engine.js."
        )

    def test_engine_exports_required_functions(self) -> None:
        """Engine exports createGame, placeShips, and fireShot as functions."""
        script = r"""
let engine;
try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
for (const fnName of ['createGame', 'placeShips', 'fireShot']) {
  if (typeof engine[fnName] !== 'function') {
    throw new Error(fnName + ' must be exported as a function');
  }
}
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
            f"Engine export check failed: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

    def test_engine_can_create_place_and_fire(self) -> None:
        """Engine creates a game, accepts valid placement, and returns shot result contract."""
        script = r"""
let engine;
try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
const gameId = engine.createGame();
if (!(typeof gameId === 'string' || typeof gameId === 'number')) {
  throw new Error('createGame should return a game id');
}
const p1 = [
  { row: 0, col: 0, length: 5, orientation: 'horizontal' },
  { row: 2, col: 0, length: 4, orientation: 'horizontal' },
  { row: 4, col: 0, length: 3, orientation: 'horizontal' },
  { row: 6, col: 0, length: 3, orientation: 'horizontal' },
  { row: 8, col: 0, length: 2, orientation: 'horizontal' },
];
const p2 = [
  { row: 0, col: 6, length: 5, orientation: 'vertical' },
  { row: 0, col: 8, length: 4, orientation: 'vertical' },
  { row: 5, col: 8, length: 3, orientation: 'vertical' },
  { row: 7, col: 0, length: 3, orientation: 'horizontal' },
  { row: 9, col: 5, length: 2, orientation: 'horizontal' },
];
engine.placeShips(gameId, 'p1', p1);
engine.placeShips(gameId, 'p2', p2);
const shot = engine.fireShot(gameId, 0, 6);
if (!shot || !['hit', 'miss', 'sink'].includes(shot.result)) {
  throw new Error('fireShot result must include hit|miss|sink');
}
if (typeof shot.gameOver !== 'boolean') throw new Error('gameOver must be boolean');
if (!('winner' in shot)) throw new Error('winner key must exist');
if (shot.gameOver === false && shot.winner !== null) throw new Error('winner must be null when gameOver is false');
console.log('OK');
"""
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=12,
        )
        assert proc.returncode == 0, (
            f"Engine integration check failed: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

    def test_rejects_adjacent_or_overlapping_ships(self) -> None:
        """Engine rejects invalid placements where ships overlap or touch."""
        script = r"""
let engine;
try { engine = require('/app/game-engine.js'); } catch (e) { engine = require('/app/src/game-engine.js'); }
const gameId = engine.createGame();
const bad = [
  { row: 0, col: 0, length: 5, orientation: 'horizontal' },
  { row: 1, col: 1, length: 4, orientation: 'horizontal' }, // touches diagonally
  { row: 4, col: 0, length: 3, orientation: 'horizontal' },
  { row: 6, col: 0, length: 3, orientation: 'horizontal' },
  { row: 8, col: 0, length: 2, orientation: 'horizontal' },
];
let failed = false;
try {
  engine.placeShips(gameId, 'p1', bad);
} catch (_) {
  failed = true;
}
if (!failed) throw new Error('Expected placement to be rejected');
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
            f"Invalid placement check failed: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
        assert "OK" in proc.stdout

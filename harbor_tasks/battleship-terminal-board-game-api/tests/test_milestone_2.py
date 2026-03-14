"""Tests for milestone 2. Run alone with: pytest tests/test_milestone_2.py"""

import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path

import httpx


class TestMilestone2:
    """Milestone 2: Implement database interaction for players, games, and scores."""

    _server_proc: subprocess.Popen | None = None
    _base_url = "http://localhost:3112"

    @classmethod
    def _start_server(cls) -> None:
        """Start server so startup-initialized DB artifacts can be validated."""
        if cls._server_proc is not None:
            return
        env = {"PORT": "3112", **os.environ}
        cls._server_proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(30):
            try:
                r = httpx.get(f"{cls._base_url}/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except Exception:
                pass
            time.sleep(0.2)
        cls._stop_server()
        raise RuntimeError("Server did not become ready for milestone 2 DB checks")

    @classmethod
    def _stop_server(cls) -> None:
        """Stop server process started for milestone 2 checks."""
        if cls._server_proc is None:
            return
        try:
            cls._server_proc.terminate()
            cls._server_proc.wait(timeout=2)
        except Exception:
            pass
        finally:
            cls._server_proc = None

    @classmethod
    def teardown_class(cls) -> None:
        cls._stop_server()

    def test_data_directory_and_db_exist(self) -> None:
        """Database is persisted at /app/data/games.db and data directory exists."""
        self._start_server()
        data_dir = Path("/app/data")
        db_path = Path("/app/data/games.db")
        assert data_dir.exists() and data_dir.is_dir(), "Expected /app/data directory"
        assert db_path.exists(), "Expected database at /app/data/games.db"

    def test_required_tables_and_snake_case_columns(self) -> None:
        """Required tables exist and use snake_case column names."""
        self._start_server()
        conn = sqlite3.connect("/app/data/games.db")
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).fetchall()
            }
            for required in ("players", "games", "shots", "scores"):
                assert required in tables, f"Missing required table: {required}"

            players_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(players)").fetchall()
            }
            games_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(games)").fetchall()
            }
            shots_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(shots)").fetchall()
            }
            scores_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(scores)").fetchall()
            }

            assert {"id", "name"}.issubset(players_cols)
            assert {"id", "player1_id", "player2_id", "state"}.issubset(games_cols)
            assert {"game_id", "shooter_id", "row", "col", "result"}.issubset(shots_cols)
            assert {"player_id", "wins", "total_games"}.issubset(scores_cols)
            assert "playerId" not in players_cols | games_cols | shots_cols | scores_cols
            assert "totalGames" not in scores_cols
        finally:
            conn.close()

    def test_uses_better_sqlite3(self) -> None:
        """Application uses better-sqlite3 dependency and references it in implementation code."""
        pkg = Path("/app/package.json")
        assert pkg.exists(), "package.json not found at /app/package.json"
        data = json.loads(pkg.read_text())
        deps = dict(data.get("dependencies", {}))
        assert "better-sqlite3" in deps, (
            f"Instruction requires better-sqlite3 for SQLite. dependencies: {list(deps.keys())}"
        )
        js_files = []
        for pattern in ("*.js", "*.cjs", "*.mjs"):
            js_files.extend(Path("/app").rglob(pattern))
        code_files = [p for p in js_files if "node_modules" not in p.parts]
        assert code_files, "No JavaScript source files found under /app"
        usage_found = False
        usage_hints = []
        for path in code_files:
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if "better-sqlite3" in text:
                usage_found = True
                usage_hints.append(str(path))
                has_import = (
                    "require('better-sqlite3')" in text
                    or 'require("better-sqlite3")' in text
                )
                has_esm_import = (
                    "from 'better-sqlite3'" in text or 'from "better-sqlite3"' in text
                )
                has_db_open = (
                    "new Database(" in text
                    or "betterSqlite3(" in text
                    or "sqlite(" in text
                )
                if has_import or has_esm_import:
                    if has_db_open:
                        return
        assert usage_found, (
            "better-sqlite3 must be referenced in implementation code, not only in package.json"
        )
        raise AssertionError(
            "Found better-sqlite3 mention but no clear DB initialization usage pattern. "
            f"Files with mention: {usage_hints}"
        )

    def test_dependencies_are_pinned_and_required(self) -> None:
        """package.json pins dependency versions and includes express + better-sqlite3."""
        pkg = Path("/app/package.json")
        assert pkg.exists(), "package.json not found at /app/package.json"
        data = json.loads(pkg.read_text())
        deps = dict(data.get("dependencies", {}))
        assert "express" in deps, "express dependency is required"
        assert "better-sqlite3" in deps, "better-sqlite3 dependency is required"
        for name, ver in {**deps, **dict(data.get('devDependencies', {}))}.items():
            assert isinstance(ver, str), f"Version for {name} must be a string"
            assert not ver.lstrip().startswith(("^", "~")), (
                f"Dependency {name} must be pinned exactly, got {ver}"
            )

    def test_engine_rejects_invalid_placements_and_bad_state(self) -> None:
        """Engine rejects invalid placements, pre-ready shots, and duplicate shots."""
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch { engine = require('/app/src/game-engine.js'); }
        const g = engine.createGame();
        const gameId = typeof g === 'string' ? g : (g.id || g.gameId);
        if (!gameId) throw new Error('missing game id');

        const valid = [
          {row:0,col:0,length:5,orientation:'horizontal'},
          {row:2,col:0,length:4,orientation:'horizontal'},
          {row:4,col:0,length:3,orientation:'horizontal'},
          {row:6,col:0,length:3,orientation:'horizontal'},
          {row:8,col:0,length:2,orientation:'horizontal'}
        ];

        let badStateCaught = false;
        try { engine.fireShot(gameId, 0, 0); } catch { badStateCaught = true; }
        if (!badStateCaught) throw new Error('Expected fireShot to fail before both placements');

        let overlapCaught = false;
        try {
          engine.placeShips(gameId, 'p1', [
            {row:0,col:0,length:5,orientation:'horizontal'},
            {row:0,col:0,length:4,orientation:'horizontal'},
            {row:4,col:0,length:3,orientation:'horizontal'},
            {row:6,col:0,length:3,orientation:'horizontal'},
            {row:8,col:0,length:2,orientation:'horizontal'}
          ]);
        } catch { overlapCaught = true; }
        if (!overlapCaught) throw new Error('Expected overlap placement rejection');

        const g2 = engine.createGame();
        const gameId2 = typeof g2 === 'string' ? g2 : (g2.id || g2.gameId);
        let adjacentCaught = false;
        try {
          engine.placeShips(gameId2, 'p1', [
            {row:0,col:0,length:5,orientation:'horizontal'},
            {row:1,col:5,length:4,orientation:'horizontal'},
            {row:3,col:0,length:3,orientation:'horizontal'},
            {row:5,col:0,length:3,orientation:'horizontal'},
            {row:7,col:0,length:2,orientation:'horizontal'}
          ]);
        } catch { adjacentCaught = true; }
        if (!adjacentCaught) throw new Error('Expected adjacent placement rejection');

        const g3 = engine.createGame();
        const gameId3 = typeof g3 === 'string' ? g3 : (g3.id || g3.gameId);
        let boundsCaught = false;
        try {
          engine.placeShips(gameId3, 'p1', [
            {row:0,col:0,length:5,orientation:'horizontal'},
            {row:2,col:0,length:4,orientation:'horizontal'},
            {row:4,col:0,length:3,orientation:'horizontal'},
            {row:6,col:0,length:3,orientation:'horizontal'},
            {row:9,col:9,length:2,orientation:'horizontal'}
          ]);
        } catch { boundsCaught = true; }
        if (!boundsCaught) throw new Error('Expected out-of-bounds rejection');

        engine.placeShips(gameId3, 'p1', valid);
        engine.placeShips(gameId3, 'p2', [
          {row:0,col:6,length:5,orientation:'vertical'},
          {row:1,col:8,length:4,orientation:'vertical'},
          {row:6,col:6,length:3,orientation:'vertical'},
          {row:6,col:8,length:3,orientation:'vertical'},
          {row:8,col:1,length:2,orientation:'horizontal'}
        ]);
        const result = engine.fireShot(gameId3, 0, 0);
        if (!result || typeof result !== 'object') throw new Error('fireShot must return an object');
        if (!['hit','miss','sink'].includes(result.result)) throw new Error('shot result invalid');
        // Rotate turn, then ensure duplicate on same target cell is rejected.
        engine.fireShot(gameId3, 9, 9);
        let duplicateCaught = false;
        try { engine.fireShot(gameId3, 0, 0); } catch { duplicateCaught = true; }
        if (!duplicateCaught) throw new Error('Expected duplicate-shot rejection in engine');
        if (!Object.prototype.hasOwnProperty.call(result, 'gameOver')) throw new Error('Missing gameOver in fireShot response');
        if (!Object.prototype.hasOwnProperty.call(result, 'winner')) throw new Error('Missing winner in fireShot response');
        if (typeof result.gameOver !== 'boolean') throw new Error('gameOver must be boolean');
        if (!(result.winner === null || typeof result.winner === 'string')) throw new Error('winner must be null or string');
        console.log('OK');
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        assert proc.returncode == 0, f"engine rules script failed: {proc.stderr}"
        assert "OK" in proc.stdout

    def test_engine_enforces_exact_fleet_lengths(self) -> None:
        """Engine rejects placements when fleet lengths are not exactly 5,4,3,3,2."""
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch { engine = require('/app/src/game-engine.js'); }
        const g = engine.createGame();
        const gameId = typeof g === 'string' ? g : (g.id || g.gameId);
        let caught = false;
        try {
          engine.placeShips(gameId, 'p1', [
            {row:0,col:0,length:5,orientation:'horizontal'},
            {row:2,col:0,length:4,orientation:'horizontal'},
            {row:4,col:0,length:3,orientation:'horizontal'},
            {row:6,col:0,length:3,orientation:'horizontal'},
            {row:8,col:0,length:4,orientation:'horizontal'}
          ]);
        } catch {
          caught = true;
        }
        if (!caught) throw new Error('Expected rejection for incorrect fleet lengths');
        console.log('OK');
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        assert proc.returncode == 0, f"fleet-length script failed: {proc.stderr}"
        assert "OK" in proc.stdout

    def test_engine_enforces_fleet_order_5_4_3_3_2(self) -> None:
        """Engine rejects placements that use valid lengths but in the wrong order."""
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch { engine = require('/app/src/game-engine.js'); }
        const g = engine.createGame();
        const gameId = typeof g === 'string' ? g : (g.id || g.gameId);
        let caught = false;
        try {
          engine.placeShips(gameId, 'p1', [
            {row:0,col:0,length:4,orientation:'horizontal'},
            {row:2,col:0,length:5,orientation:'horizontal'},
            {row:4,col:0,length:3,orientation:'horizontal'},
            {row:6,col:0,length:3,orientation:'horizontal'},
            {row:8,col:0,length:2,orientation:'horizontal'}
          ]);
        } catch {
          caught = true;
        }
        if (!caught) throw new Error('Expected rejection for incorrect fleet order (must be 5,4,3,3,2)');
        console.log('OK');
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        assert proc.returncode == 0, f"fleet-order script failed: {proc.stderr}"
        assert "OK" in proc.stdout

    def test_engine_uses_10x10_board_bounds(self) -> None:
        """Engine accepts row/col 0..9 and rejects row/col 10, validating 10x10 board bounds."""
        script = r"""
        let engine;
        try { engine = require('/app/game-engine.js'); } catch { engine = require('/app/src/game-engine.js'); }
        const g = engine.createGame();
        const gameId = typeof g === 'string' ? g : (g.id || g.gameId);
        const p1 = [
          {row:0,col:0,length:5,orientation:'horizontal'},
          {row:2,col:0,length:4,orientation:'horizontal'},
          {row:4,col:0,length:3,orientation:'horizontal'},
          {row:6,col:0,length:3,orientation:'horizontal'},
          {row:8,col:0,length:2,orientation:'horizontal'}
        ];
        const p2 = [
          {row:0,col:5,length:5,orientation:'vertical'},
          {row:1,col:7,length:4,orientation:'vertical'},
          {row:6,col:5,length:3,orientation:'vertical'},
          {row:6,col:7,length:3,orientation:'vertical'},
          {row:9,col:0,length:2,orientation:'horizontal'}
        ];
        engine.placeShips(gameId, 'p1', p1);
        engine.placeShips(gameId, 'p2', p2);
        const edge = engine.fireShot(gameId, 0, 9);
        if (!edge || !['hit','miss','sink'].includes(edge.result)) throw new Error('Expected valid in-bounds shot at col=9');
        let caught = false;
        try { engine.fireShot(gameId, 10, 0); } catch { caught = true; }
        if (!caught) throw new Error('Expected rejection for row=10 on 10x10 board');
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
        assert proc.returncode == 0, f"board-boundary script failed: {proc.stderr}"
        assert "OK" in proc.stdout

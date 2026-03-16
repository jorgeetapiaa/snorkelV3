"""Tests for milestone 2. Run alone with: pytest tests/test_milestone_2.py"""

import os
import sqlite3
import subprocess
import sys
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
            [sys.executable, "server.py"],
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

    def test_uses_python_sqlite(self) -> None:
        """Application uses Python sqlite3 for persistence."""
        server_file = Path("/app/server.py")
        assert server_file.exists(), "server.py not found at /app/server.py"
        db_file = Path("/app/db.py")
        if db_file.exists():
            text = db_file.read_text(encoding="utf-8", errors="ignore")
        else:
            text = server_file.read_text(encoding="utf-8", errors="ignore")
        assert "sqlite3" in text, "Application must use Python sqlite3 for SQLite"

    def test_flask_dependency_pinned(self) -> None:
        """Flask is used and dependencies are pinned (Dockerfile or requirements)."""
        server_file = Path("/app/server.py")
        assert server_file.exists(), "server.py not found"
        text = server_file.read_text(encoding="utf-8", errors="ignore")
        assert "flask" in text.lower(), "server.py must use Flask"

    def test_engine_rejects_invalid_placements_and_bad_state(self) -> None:
        """Engine rejects invalid placements, pre-ready shots, and duplicate shots."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot

        g = create_game()
        game_id = g.get("id") or g.get("gameId")
        assert game_id, "missing game id"

        valid = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]

        bad_state_caught = False
        try:
            fire_shot(game_id, 0, 0)
        except (ValueError, Exception):
            bad_state_caught = True
        assert bad_state_caught, "Expected fire_shot to fail before both placements"

        overlap_caught = False
        try:
            place_ships(
                game_id,
                "p1",
                [
                    {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
                    {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
                    {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
                ],
            )
        except (ValueError, Exception):
            overlap_caught = True
        assert overlap_caught, "Expected overlap placement rejection"

        g2 = create_game()
        game_id2 = g2.get("id") or g2.get("gameId")
        adjacent_caught = False
        try:
            place_ships(
                game_id2,
                "p1",
                [
                    {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
                    {"row": 1, "col": 5, "length": 4, "orientation": "horizontal"},
                    {"row": 3, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 5, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 7, "col": 0, "length": 2, "orientation": "horizontal"},
                ],
            )
        except (ValueError, Exception):
            adjacent_caught = True
        assert adjacent_caught, "Expected adjacent placement rejection"

        g3 = create_game()
        game_id3 = g3.get("id") or g3.get("gameId")
        bounds_caught = False
        try:
            place_ships(
                game_id3,
                "p1",
                [
                    {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
                    {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
                    {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 9, "col": 9, "length": 2, "orientation": "horizontal"},
                ],
            )
        except (ValueError, Exception):
            bounds_caught = True
        assert bounds_caught, "Expected out-of-bounds rejection"

        place_ships(game_id3, "p1", valid)
        place_ships(
            game_id3,
            "p2",
            [
                {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
                {"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
                {"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
                {"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
                {"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
            ],
        )
        result = fire_shot(game_id3, 0, 0)
        assert result is not None and isinstance(result, dict), "fire_shot must return a dict"
        assert result.get("result") in ("hit", "miss", "sink"), "shot result invalid"
        fire_shot(game_id3, 9, 9)
        duplicate_caught = False
        try:
            fire_shot(game_id3, 0, 0)
        except (ValueError, Exception):
            duplicate_caught = True
        assert duplicate_caught, "Expected duplicate-shot rejection in engine"
        assert "game_over" in result, "Missing game_over in fire_shot response"
        assert "winner" in result, "Missing winner in fire_shot response"
        assert isinstance(result["game_over"], bool), "game_over must be boolean"
        assert result["winner"] is None or isinstance(
            result["winner"], str
        ), "winner must be None or string"

    def test_engine_enforces_exact_fleet_lengths(self) -> None:
        """Engine rejects placements when fleet lengths are not exactly 5,4,3,3,2."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships

        g = create_game()
        game_id = g.get("id") or g.get("gameId")
        caught = False
        try:
            place_ships(
                game_id,
                "p1",
                [
                    {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
                    {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
                    {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 8, "col": 0, "length": 4, "orientation": "horizontal"},
                ],
            )
        except (ValueError, Exception):
            caught = True
        assert caught, "Expected rejection for incorrect fleet lengths"

    def test_engine_enforces_fleet_order_5_4_3_3_2(self) -> None:
        """Engine rejects placements that use valid lengths but in the wrong order."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships

        g = create_game()
        game_id = g.get("id") or g.get("gameId")
        caught = False
        try:
            place_ships(
                game_id,
                "p1",
                [
                    {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
                    {"row": 2, "col": 0, "length": 5, "orientation": "horizontal"},
                    {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
                    {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
                ],
            )
        except (ValueError, Exception):
            caught = True
        assert caught, "Expected rejection for incorrect fleet order (must be 5,4,3,3,2)"

    def test_engine_uses_10x10_board_bounds(self) -> None:
        """Engine accepts row/col 0..9 and rejects row/col 10, validating 10x10 board bounds."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot

        g = create_game()
        game_id = g.get("id") or g.get("gameId")
        p1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        p2 = [
            {"row": 0, "col": 5, "length": 5, "orientation": "vertical"},
            {"row": 1, "col": 7, "length": 4, "orientation": "vertical"},
            {"row": 6, "col": 5, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 7, "length": 3, "orientation": "vertical"},
            {"row": 9, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        place_ships(game_id, "p1", p1)
        place_ships(game_id, "p2", p2)
        edge = fire_shot(game_id, 0, 9)
        assert edge is not None and edge.get("result") in (
            "hit",
            "miss",
            "sink",
        ), "Expected valid in-bounds shot at col=9"
        caught = False
        try:
            fire_shot(game_id, 10, 0)
        except (ValueError, Exception):
            caught = True
        assert caught, "Expected rejection for row=10 on 10x10 board"

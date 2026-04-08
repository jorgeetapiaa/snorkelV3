"""Tests for milestone 1. Run alone with: pytest tests/test_m1.py"""

import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx

from conftest import (
    API_BASE,
    GAMES_DB,
    SERVER_FILE,
    _engine_game_id,
    _engine_path,
    _fleet_p1,
    _fleet_p2,
    _init_games_db_schema,
    _register_player,
    _seed_engine_game,
    _wait_for_server,
)

# Engine integration tests register these ids in /app/data/games.db before place_ships (see task instruction).
ENGINE_P1 = "p1"
ENGINE_P2 = "p2"
ENGINE_ALICE = "alice"
ENGINE_BOB = "bob"


class TestMilestone1:
    """Milestone 1: Game engine + Django API + SQLite."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert _engine_path().exists(), "Expected /app/game_engine.py or /app/src/game_engine.py"

    def test_create_game_returns_id_key(self) -> None:
        """create_game return dict includes id (spec); gameId alone is insufficient."""
        assert _engine_path().exists()
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game
        g = create_game()
        _engine_game_id(g)

    def test_game_engine_exports_and_smoke_flow(self) -> None:
        """Engine exports create_game/place_ships/fire_shot and runs a basic flow."""
        assert _engine_path().exists()
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot
        g = create_game()
        game_id = _engine_game_id(g)
        _seed_engine_game(game_id, ENGINE_P1, ENGINE_P2)
        p1 = _fleet_p1()
        p2 = _fleet_p2()
        place_ships(game_id, ENGINE_P1, p1)
        place_ships(game_id, ENGINE_P2, p2)
        shot = fire_shot(game_id, 0, 0)
        assert shot and isinstance(shot, dict)
        assert shot.get("result") in ("hit", "miss", "sink")
        assert "game_over" in shot and "winner" in shot
        assert isinstance(shot["game_over"], bool)

    def test_engine_accepts_arbitrary_player_ids(self) -> None:
        """Engine accepts arbitrary string player IDs when they are registered for the game in SQLite."""
        assert _engine_path().exists()
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot
        g = create_game()
        game_id = _engine_game_id(g)
        _seed_engine_game(game_id, ENGINE_ALICE, ENGINE_BOB)
        place_ships(game_id, ENGINE_ALICE, _fleet_p1())
        place_ships(game_id, ENGINE_BOB, _fleet_p2())
        shot = fire_shot(game_id, 0, 0)
        assert shot and shot.get("result") in ("hit", "miss", "sink")

    def test_data_directory_and_db_exist(self, server) -> None:
        """Database is persisted at /app/data/games.db."""
        assert Path("/app/data").exists() and Path("/app/data").is_dir()
        assert Path("/app/data/games.db").exists()

    def test_required_tables_and_snake_case_columns(self, server) -> None:
        """Required tables exist and use snake_case column names."""
        conn = sqlite3.connect("/app/data/games.db")
        try:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            for required in ("players", "games", "shots", "scores"):
                assert required in tables
            players_cols = {row[1] for row in conn.execute("PRAGMA table_info(players)").fetchall()}
            games_cols = {row[1] for row in conn.execute("PRAGMA table_info(games)").fetchall()}
            shots_cols = {row[1] for row in conn.execute("PRAGMA table_info(shots)").fetchall()}
            scores_cols = {row[1] for row in conn.execute("PRAGMA table_info(scores)").fetchall()}
            assert {"id", "name"}.issubset(players_cols)
            assert {"id", "player1_id", "player2_id", "state"}.issubset(games_cols)
            assert {"id", "game_id", "shooter_id", "row", "col", "result"}.issubset(shots_cols)
            assert {"player_id", "wins", "total_games"}.issubset(scores_cols)
            assert "playerId" not in players_cols | games_cols | shots_cols | scores_cols
        finally:
            conn.close()

    def test_uses_python_sqlite(self) -> None:
        """Application uses Python sqlite3 for persistence."""
        for py_dir in [Path("/app"), Path("/app/src")]:
            if not py_dir.is_dir():
                continue
            for path in py_dir.glob("*.py"):
                if "sqlite3" in path.read_text(encoding="utf-8", errors="ignore"):
                    return
        raise AssertionError("No Python file in /app or /app/src imports sqlite3")

    def test_server_imports_django_packages(self) -> None:
        """server.py imports Django submodules (bare import django alone is insufficient) or WSGI bootstrap."""
        assert SERVER_FILE.exists()
        src = SERVER_FILE.read_text(encoding="utf-8", errors="ignore")
        code_lines: list[str] = []
        for ln in src.splitlines():
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            code_lines.append(ln)
        block = "\n".join(code_lines)
        imports_from_django = bool(re.search(r"(?m)^\s*from\s+django\.", block))
        uses_wsgi_app = "get_wsgi_application" in block
        only_bare_import_django = bool(re.search(r"(?m)^\s*import\s+django\b", block)) and not imports_from_django
        assert not only_bare_import_django, "server.py must use from django.* imports, not only import django"
        assert imports_from_django or uses_wsgi_app, (
            "server.py must import Django (e.g. from django.*) or use get_wsgi_application"
        )

    def test_server_uses_django_dev_entrypoint(self) -> None:
        """server.py starts the app via Django management (runserver or execute_from_command_line)."""
        assert SERVER_FILE.exists()
        content = SERVER_FILE.read_text(encoding="utf-8", errors="ignore")
        stripped = "\n".join(
            ln for ln in content.splitlines() if ln.strip() and not ln.strip().startswith("#")
        )
        uses_entrypoint = bool(re.search(r"execute_from_command_line", stripped)) or bool(
            re.search(r"call_command\s*\([^)]*['\"]runserver['\"]", stripped, re.DOTALL)
        )
        assert uses_entrypoint, (
            "server.py must call Django execute_from_command_line or call_command(..., 'runserver', ...)"
        )

    def test_django_runtime_project_loads(self, server) -> None:
        """A real Django project must load via DJANGO_SETTINGS_MODULE and expose management commands."""
        assert SERVER_FILE.exists()
        src = SERVER_FILE.read_text(encoding="utf-8", errors="ignore")
        m = re.search(
            r"""setdefault\s*\(\s*['\"]DJANGO_SETTINGS_MODULE['\"]\s*,\s*['\"]([^'\"]+)['\"]""",
            src,
        )
        assert m, "server.py must set DJANGO_SETTINGS_MODULE with os.environ.setdefault"
        settings_mod = m.group(1)
        script = (
            "import os, sys; sys.path.insert(0, '/app'); "
            f"os.environ.setdefault('DJANGO_SETTINGS_MODULE', {settings_mod!r}); "
            "import django; django.setup(); "
            "from django.core import management; "
            "assert 'runserver' in management.get_commands()"
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=45,
        )
        assert proc.returncode == 0, (
            f"Django django.setup() or management commands failed: stderr={proc.stderr!r} stdout={proc.stdout!r}"
        )

    def test_engine_place_ships_rejects_unregistered_player(self, server) -> None:
        """place_ships rejects a player_id not in players or not assigned to that game in games.db."""
        assert _engine_path().exists()
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships
        g = create_game()
        game_id = _engine_game_id(g)
        _seed_engine_game(game_id, ENGINE_P1, ENGINE_P2)
        caught = False
        try:
            place_ships(game_id, "not-a-registered-player-id", _fleet_p1())
        except (ValueError, Exception):
            caught = True
        assert caught, "place_ships must reject unregistered or unknown player_id"

    def test_engine_rejects_ships_touching_diagonally(self, server) -> None:
        """Engine rejects ship placements that touch another ship diagonally."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships
        g = create_game()
        game_id = _engine_game_id(g)
        _seed_engine_game(game_id, ENGINE_P1, ENGINE_P2)
        touching_fleet = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 1, "col": 1, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        caught = False
        try:
            place_ships(game_id, ENGINE_P1, touching_fleet)
        except (ValueError, Exception):
            caught = True
        assert caught, "Engine must reject ships that touch diagonally"

    def test_engine_rejects_invalid_placements(self, server) -> None:
        """Engine rejects invalid placements, pre-ready shots, and duplicate shots."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot
        g = create_game()
        game_id = _engine_game_id(g)
        _seed_engine_game(game_id, ENGINE_P1, ENGINE_P2)
        valid = _fleet_p1()
        bad_state = False
        try:
            fire_shot(game_id, 0, 0)
        except (ValueError, Exception):
            bad_state = True
        assert bad_state
        overlap = False
        try:
            place_ships(game_id, ENGINE_P1, [
                {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
                {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
                *_fleet_p1()[2:],
            ])
        except (ValueError, Exception):
            overlap = True
        assert overlap
        g2 = create_game()
        game_id2 = _engine_game_id(g2)
        _seed_engine_game(game_id2, ENGINE_P1, ENGINE_P2)
        place_ships(game_id2, ENGINE_P1, valid)
        place_ships(game_id2, ENGINE_P2, _fleet_p2())
        fire_shot(game_id2, 0, 0)
        fire_shot(game_id2, 9, 9)
        dup = False
        try:
            fire_shot(game_id2, 0, 0)
        except (ValueError, Exception):
            dup = True
        assert dup

    def test_engine_enforces_fleet_lengths(self, server) -> None:
        """Engine rejects incorrect fleet lengths and order."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships
        for bad_fleet in [
            [_fleet_p1()[0], _fleet_p1()[1], _fleet_p1()[2], _fleet_p1()[3], {"row": 8, "col": 0, "length": 4, "orientation": "horizontal"}],
            [{"row": 0, "col": 0, "length": 4, "orientation": "horizontal"}, {"row": 2, "col": 0, "length": 5, "orientation": "horizontal"}, *_fleet_p1()[2:]],
        ]:
            g = create_game()
            game_id = _engine_game_id(g)
            _seed_engine_game(game_id, ENGINE_P1, ENGINE_P2)
            caught = False
            try:
                place_ships(game_id, ENGINE_P1, bad_fleet)
            except (ValueError, Exception):
                caught = True
            assert caught

    def test_engine_10x10_bounds(self, server) -> None:
        """Engine accepts 0..9 and rejects row/col 10."""
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot
        g = create_game()
        game_id = _engine_game_id(g)
        _seed_engine_game(game_id, ENGINE_P1, ENGINE_P2)
        place_ships(game_id, ENGINE_P1, _fleet_p1())
        place_ships(game_id, ENGINE_P2, [
            {"row": 0, "col": 5, "length": 5, "orientation": "vertical"},
            {"row": 1, "col": 7, "length": 4, "orientation": "vertical"},
            {"row": 6, "col": 5, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 7, "length": 3, "orientation": "vertical"},
            {"row": 9, "col": 0, "length": 2, "orientation": "horizontal"},
        ])
        assert fire_shot(game_id, 0, 9).get("result") in ("hit", "miss", "sink")
        caught = False
        try:
            fire_shot(game_id, 10, 0)
        except (ValueError, Exception):
            caught = True
        assert caught

    def test_full_api_flow_with_scores_and_history(self, server) -> None:
        """Register, create/join, place, shoot, verify scores/history."""
        p1_id = _register_player(API_BASE, "Player-A")
        p2_id = _register_player(API_BASE, "Player-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_body = game.json()
        assert game_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = game_body["gameId"]
        join = httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        assert join.status_code == 200
        join_body = join.json()
        assert join_body.get("status") == "active", "POST /games/:id/join must return status active"
        assert join_body.get("gameId") == game_id
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": 0, "col": 0}, timeout=4.0).status_code == 400
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        p2_cells = [(0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (1, 8), (2, 8), (3, 8), (4, 8), (6, 6), (7, 6), (8, 6), (6, 8), (7, 8), (8, 8), (8, 1), (8, 2)]
        p2_miss = [(9, 9), (9, 8), (9, 7), (9, 6), (9, 5), (9, 4), (9, 3), (9, 2), (9, 1), (7, 9), (6, 9), (5, 9), (4, 9), (3, 9), (2, 9), (1, 9), (0, 9)]
        p1_won = False
        for idx, (row, col) in enumerate(p2_cells):
            shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": row, "col": col}, timeout=4.0)
            assert shot.status_code == 200
            data = shot.json()
            assert data.get("result") in ("hit", "miss", "sink")
            assert "gameOver" in data and "winner" in data
            if data.get("gameOver"):
                assert data.get("winner") is not None, "winner must be set when gameOver is true"
                p1_won = data.get("winner") == p1_id
                break
            assert data.get("winner") is None, "winner must be null when gameOver is false"
            mr, mc = p2_miss[idx]
            p2_res = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": mr, "col": mc}, timeout=4.0)
            assert p2_res.status_code == 200
            p2_data = p2_res.json()
            if not p2_data.get("gameOver"):
                assert p2_data.get("winner") is None, "winner must be null when gameOver is false"
        assert p1_won
        history = httpx.get(f"{API_BASE}/games/{game_id}/history", timeout=4.0)
        assert history.status_code == 200
        hist_json = history.json()
        hist = hist_json if isinstance(hist_json, list) else hist_json.get("history", [])
        assert len(hist) >= 1
        assert all(k in hist[0] for k in ("shooterId", "row", "col", "result"))
        scores = httpx.get(f"{API_BASE}/scores", timeout=4.0)
        assert scores.status_code == 200
        by_id = {r["playerId"]: r for r in scores.json().get("scores", []) if "playerId" in r}
        assert p1_id in by_id and p2_id in by_id
        assert by_id[p1_id]["name"] == "Player-A", "GET /scores entries must include correct name from registration"
        assert by_id[p2_id]["name"] == "Player-B"
        assert by_id[p1_id]["wins"] >= 1
        assert by_id[p1_id]["totalGames"] >= 1, "Winner must have totalGames incremented"
        assert by_id[p2_id]["totalGames"] >= 1, "Loser must have totalGames incremented"

    def test_get_games_returns_player1id_player2id(self, server) -> None:
        """GET /games/:gameId returns player1Id and player2Id fields."""
        p1 = _register_player(API_BASE, "GetGames-A")
        p2 = _register_player(API_BASE, "GetGames-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        r = httpx.get(f"{API_BASE}/games/{game_id}", timeout=4.0)
        assert r.status_code == 200
        data = r.json()
        assert "status" in data, "GET /games must include status"
        assert data["status"] in ("waiting", "active", "finished")
        assert "player1Id" in data, "GET /games must include player1Id"
        assert "player2Id" in data, "GET /games must include player2Id"
        assert data["player1Id"] == p1
        assert data["player2Id"] == p2

    def test_api_responses_are_json(self, server) -> None:
        """All API responses return JSON with Content-Type application/json."""
        p1 = _register_player(API_BASE, "JsonCheck-A")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        endpoints = [
            (httpx.get, "/health", {}),
            (httpx.get, f"/games/{game_id}", {}),
            (httpx.get, "/scores", {}),
        ]
        for method, path, kwargs in endpoints:
            r = method(f"{API_BASE}{path}", timeout=4.0, **kwargs)
            assert "application/json" in r.headers.get("content-type", "").lower(), (
                f"{method.__name__} {path} must return Content-Type application/json"
            )
            r.json()

    def test_cors_get_health_allows_browser_origin(self, server) -> None:
        """GET responses include Access-Control-Allow-Origin for cross-origin browser UI."""
        origin = "http://127.0.0.1:3000"
        r = httpx.get(f"{API_BASE}/health", headers={"Origin": origin}, timeout=4.0)
        assert r.status_code == 200
        acao = (r.headers.get("access-control-allow-origin") or "").strip()
        assert acao in ("*", origin), (
            f"Access-Control-Allow-Origin must allow UI origin or *, got {acao!r}"
        )

    def test_cors_post_register_allows_browser_origin(self, server) -> None:
        """POST from a browser Origin receives Access-Control-Allow-Origin per task CORS requirement."""
        origin = "http://127.0.0.1:3000"
        r = httpx.post(
            f"{API_BASE}/register",
            json={"name": "CorsPostCheck"},
            headers={"Origin": origin},
            timeout=4.0,
        )
        assert r.status_code == 201
        acao = (r.headers.get("access-control-allow-origin") or "").strip()
        assert acao in ("*", origin), (
            f"POST register must echo CORS allow origin, got {acao!r}"
        )

    def test_cors_options_preflight_succeeds(self, server) -> None:
        """OPTIONS preflight for cross-origin POST succeeds with allow-origin and allow-methods."""
        origin = "http://127.0.0.1:3000"
        r = httpx.request(
            "OPTIONS",
            f"{API_BASE}/register",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
            timeout=4.0,
        )
        assert r.status_code in (200, 204), (
            f"OPTIONS preflight must succeed, got {r.status_code}: {r.text}"
        )
        acao = (r.headers.get("access-control-allow-origin") or "").strip()
        assert acao in ("*", origin), (
            f"Preflight missing Access-Control-Allow-Origin, got {acao!r}"
        )
        methods = (r.headers.get("access-control-allow-methods") or "").upper()
        assert "POST" in methods, (
            f"Preflight must allow POST (Access-Control-Allow-Methods), got {methods!r}"
        )

    def test_json_404_responses(self, server) -> None:
        """Unknown game endpoints return JSON 404."""
        for method, path, kwargs in [
            (httpx.get, "/games/does-not-exist", {}),
            (httpx.get, "/games/does-not-exist/history", {}),
            (httpx.post, "/games/does-not-exist/join", {"json": {"playerId": "missing"}}),
        ]:
            r = method(f"{API_BASE}{path}", timeout=4.0, **kwargs)
            assert r.status_code == 404
            assert "application/json" in r.headers.get("content-type", "").lower()

    def test_join_full_game_returns_400_or_404(self, server) -> None:
        """Joining a full game returns 400 or 404."""
        p1, p2, p3 = _register_player(API_BASE, "A"), _register_player(API_BASE, "B"), _register_player(API_BASE, "C")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p3}, timeout=4.0).status_code in (400, 404)

    def test_api_rejects_invalid_placement(self, server) -> None:
        """POST /games/:gameId/place returns 400 for overlapping or out-of-bounds ships."""
        p1 = _register_player(API_BASE, "BadPlace-A")
        p2 = _register_player(API_BASE, "BadPlace-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        overlapping = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/place",
            json={"playerId": p1, "ships": overlapping},
            timeout=4.0,
        )
        assert r.status_code == 400, f"Overlapping ships must return 400, got {r.status_code}"
        out_of_bounds = [
            {"row": 0, "col": 8, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r2 = httpx.post(
            f"{API_BASE}/games/{game_id}/place",
            json={"playerId": p1, "ships": out_of_bounds},
            timeout=4.0,
        )
        assert r2.status_code == 400, f"Out-of-bounds ships must return 400, got {r2.status_code}"

    def test_duplicate_shot_returns_400(self, server) -> None:
        """Shooting the same cell again returns 400; turn does not advance."""
        p1 = _register_player(API_BASE, "Dup-A")
        p2 = _register_player(API_BASE, "Dup-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0)
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 0, "col": 6}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 9}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 1, "col": 6}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 9}, timeout=4.0).status_code == 400
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 8}, timeout=4.0).status_code == 200

    def test_shot_with_unknown_player_returns_404(self, server) -> None:
        """POST /games/:gameId/shots returns 404 for an unknown player ID."""
        p1 = _register_player(API_BASE, "MissingShotPlayer-A")
        p2 = _register_player(API_BASE, "MissingShotPlayer-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        bad_player = httpx.post(
            f"{API_BASE}/games/{game_id}/shots",
            json={"playerId": "not-a-real-player", "row": 0, "col": 0},
            timeout=4.0,
        )
        assert bad_player.status_code == 404
        assert "application/json" in bad_player.headers.get("content-type", "").lower()

    def test_wrong_turn_shot_returns_400_after_game_start(self, server) -> None:
        """After both players place, shooting out of turn returns HTTP 400."""
        p1 = _register_player(API_BASE, "Turn-A")
        p2 = _register_player(API_BASE, "Turn-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0)
        assert httpx.post(
            f"{API_BASE}/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 9},
            timeout=4.0,
        ).status_code == 400, "Player 2 must not shoot before player 1's first turn"

    def test_register_persists_player_in_games_db(self, server) -> None:
        """POST /register must insert a row in /app/data/games.db players with id and name."""
        _init_games_db_schema()
        name = "SqliteRegister-Player"
        player_id = _register_player(API_BASE, name)
        conn = sqlite3.connect(str(GAMES_DB))
        try:
            row = conn.execute("SELECT id, name FROM players WHERE id = ?", (player_id,)).fetchone()
            assert row is not None, "players row missing after register"
            assert row[1] == name
        finally:
            conn.close()

    def test_shot_persisted_in_shots_table(self, server) -> None:
        """A successful shot must appear in games.db shots with matching shooter_id, row, col, result."""
        p1 = _register_player(API_BASE, "SqliteShot-A")
        p2 = _register_player(API_BASE, "SqliteShot-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        create_body = create.json()
        assert create_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = create_body["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        row, col = 0, 6
        resp = httpx.post(
            f"{API_BASE}/games/{game_id}/shots",
            json={"playerId": p1, "row": row, "col": col},
            timeout=4.0,
        )
        assert resp.status_code == 200
        body = resp.json()
        expected = body.get("result")
        assert expected in ("hit", "miss", "sink")
        conn = sqlite3.connect(str(GAMES_DB))
        try:
            srow = conn.execute(
                """SELECT shooter_id, row, col, result FROM shots
                   WHERE game_id = ? ORDER BY id DESC LIMIT 1""",
                (game_id,),
            ).fetchone()
            assert srow is not None, "shots row missing after successful shot"
            assert srow == (p1, row, col, expected)
        finally:
            conn.close()

    def test_game_end_updates_scores_in_games_db(self, server) -> None:
        """After gameOver, scores table must show wins/total_games consistent with the outcome for both players."""
        p1_id = _register_player(API_BASE, "SqliteScore-A")
        p2_id = _register_player(API_BASE, "SqliteScore-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_body = game.json()
        assert game_body.get("status") == "waiting", "POST /games must return status waiting"
        game_id = game_body["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        p2_cells = [(0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (1, 8), (2, 8), (3, 8), (4, 8), (6, 6), (7, 6), (8, 6), (6, 8), (7, 8), (8, 8), (8, 1), (8, 2)]
        p2_miss = [(9, 9), (9, 8), (9, 7), (9, 6), (9, 5), (9, 4), (9, 3), (9, 2), (9, 1), (7, 9), (6, 9), (5, 9), (4, 9), (3, 9), (2, 9), (1, 9), (0, 9)]
        winner_id = None
        for idx, (r, c) in enumerate(p2_cells):
            shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": r, "col": c}, timeout=4.0)
            assert shot.status_code == 200
            data = shot.json()
            if data.get("gameOver"):
                winner_id = data.get("winner")
                assert winner_id in (p1_id, p2_id)
                break
            assert data.get("winner") is None
            mr, mc = p2_miss[idx]
            httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": mr, "col": mc}, timeout=4.0)
        assert winner_id == p1_id
        conn = sqlite3.connect(str(GAMES_DB))
        try:
            wrow = conn.execute(
                "SELECT wins, total_games FROM scores WHERE player_id = ?",
                (p1_id,),
            ).fetchone()
            lrow = conn.execute(
                "SELECT wins, total_games FROM scores WHERE player_id = ?",
                (p2_id,),
            ).fetchone()
            assert wrow is not None and lrow is not None
            assert wrow[0] >= 1 and wrow[1] >= 1
            assert lrow[1] >= 1
        finally:
            conn.close()

    def test_db_initialized_before_any_api_request(self) -> None:
        """DB and tables exist on server startup before first HTTP call."""
        port = 5102
        proc = subprocess.Popen(
            [sys.executable, str(SERVER_FILE)],
            cwd="/app",
            env={"PORT": str(port), **os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            deadline = time.time() + 6.0
            while time.time() < deadline:
                if os.path.exists("/app/data/games.db"):
                    conn = sqlite3.connect("file:/app/data/games.db?mode=ro", uri=True)
                    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                    conn.close()
                    if {"players", "games", "shots", "scores"}.issubset(tables):
                        return
                time.sleep(0.2)
            raise AssertionError("DB not initialized on startup")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                pass

    def test_python_dependencies_pinned(self) -> None:
        """requirements.txt pins every package with PEP 440 == (exact versions only)."""
        req_file = Path("/app/requirements.txt")
        assert req_file.exists(), "Expected /app/requirements.txt"
        for raw in req_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            if line.startswith(("-r ", "--requirement ")):
                continue
            assert "==" in line, f"requirements.txt must pin with == (line: {raw!r})"
            for bad in ("~", "^", ">=", "<=", "!=", "~="):
                assert bad not in line, (
                    f"requirements.txt must use exact == pins only (found {bad} in {raw!r})"
                )

    def test_server_respects_port_override(self) -> None:
        """Server starts on overridden PORT."""
        proc = subprocess.Popen(
            [sys.executable, str(SERVER_FILE)],
            cwd="/app",
            env={"PORT": "5123", **os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert _wait_for_server("http://localhost:5123")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                proc.kill()

    def test_server_binds_to_0_0_0_0(self) -> None:
        """server.py startup config binds the HTTP server to 0.0.0.0."""
        assert SERVER_FILE.exists()
        content = SERVER_FILE.read_text(encoding="utf-8", errors="ignore")
        has_bind_address = "0.0.0.0" in content
        flask_style_host = bool(re.search(r"host\s*=", content)) or bool(
            re.search(r"""['"]host['"]\s*:""", content)
        )
        django_style = bool(re.search(r"runserver", content, re.I)) and (
            "0.0.0.0:" in content
            or "0.0.0.0'" in content
            or '0.0.0.0"' in content
            or "f\"0.0.0.0:" in content
            or "f'0.0.0.0:" in content
        )
        django_call_command = bool(re.search(r"call_command\s*\(\s*['\"]runserver['\"]", content))
        assert has_bind_address and (flask_style_host or django_style or django_call_command), (
            "Server must bind to 0.0.0.0 (e.g., Flask host= or Django runserver 0.0.0.0:PORT / call_command)"
        )

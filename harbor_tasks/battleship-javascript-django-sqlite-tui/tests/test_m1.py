"""Tests for milestone 1. Run alone with: pytest tests/test_m1.py"""

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from conftest import (
    API_BASE,
    SERVER_CMD,
    SERVER_FILE,
    _engine_path,
    _fleet_p1,
    _fleet_p2,
    _register_player,
    _wait_for_server,
)


def _run_engine(script: str) -> subprocess.CompletedProcess:
    """Run a snippet against the game engine via python."""
    engine = _engine_path()
    sys_path = str(engine.parent)
    full = f"import sys\nsys.path.insert(0, {sys_path!r})\nimport game_engine as ge\n{script}"
    return subprocess.run(
        [sys.executable, "-c", full],
        cwd="/app",
        text=True,
        capture_output=True,
        timeout=30,
    )


class TestMilestone1:
    """Milestone 1: Game engine + Django API + SQLite."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert _engine_path().exists(), "Expected /app/game_engine.py or /app/src/game_engine.py"

    def test_create_game_returns_id_key(self) -> None:
        """create_game return mapping includes id (spec); gameId alone is insufficient."""
        assert _engine_path().exists()
        proc = _run_engine(
            "g = ge.create_game()\n"
            "if not g or 'id' not in g or not g['id']:\n"
            "    raise SystemExit(1)\n"
            "import json\n"
            "print(json.dumps(g))\n"
        )
        assert proc.returncode == 0, f"create_game failed: {proc.stderr}"
        data = json.loads(proc.stdout)
        assert "id" in data and data["id"], 'create_game must return {"id": "<non-empty string>"}'

    def test_game_engine_exports_and_smoke_flow(self) -> None:
        """Engine exports create_game/place_ships/fire_shot and runs a basic flow."""
        assert _engine_path().exists()
        proc = _run_engine(
            "import json\n"
            "g = ge.create_game()\n"
            f"fleet1 = {json.dumps(_fleet_p1())}\n"
            f"fleet2 = {json.dumps(_fleet_p2())}\n"
            "ge.place_ships(g['id'], 'p1', fleet1)\n"
            "ge.place_ships(g['id'], 'p2', fleet2)\n"
            "shot = ge.fire_shot(g['id'], 0, 0)\n"
            "if not isinstance(shot, dict): raise SystemExit(1)\n"
            "if shot.get('result') not in ('hit', 'miss', 'sink'): raise SystemExit(1)\n"
            "if not isinstance(shot.get('game_over'), bool): raise SystemExit(1)\n"
            "print(json.dumps(shot))\n"
        )
        assert proc.returncode == 0, f"Engine smoke flow failed: {proc.stderr}"
        data = json.loads(proc.stdout)
        assert data["result"] in ("hit", "miss", "sink")
        assert "game_over" in data and "winner" in data

    def test_engine_accepts_arbitrary_player_ids(self) -> None:
        """Engine accepts arbitrary string player IDs."""
        assert _engine_path().exists()
        proc = _run_engine(
            "import json\n"
            "g = ge.create_game()\n"
            f"ge.place_ships(g['id'], 'alice', {json.dumps(_fleet_p1())})\n"
            f"ge.place_ships(g['id'], 'bob', {json.dumps(_fleet_p2())})\n"
            "shot = ge.fire_shot(g['id'], 0, 0)\n"
            "if shot.get('result') not in ('hit', 'miss', 'sink'): raise SystemExit(1)\n"
            "print('ok')\n"
        )
        assert proc.returncode == 0, f"Arbitrary player IDs failed: {proc.stderr}"

    def test_server_listens_on_5000_when_port_env_unset(self, server) -> None:
        """Server binds to default port 5000 when PORT is not set."""
        r = httpx.get(f"{API_BASE}/health", timeout=2.0)
        assert r.status_code == 200, (
            "Server must accept HTTP on 5000 when PORT is unset"
        )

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
            assert {"game_id", "shooter_id", "row", "col", "result"}.issubset(shots_cols)
            assert {"player_id", "wins", "total_games"}.issubset(scores_cols)
            assert "playerId" not in players_cols | games_cols | shots_cols | scores_cols
        finally:
            conn.close()

    def test_uses_python_sqlite(self) -> None:
        """Application uses Python's sqlite3 module for persistence."""
        for src_dir in [Path("/app"), Path("/app/src")]:
            if not src_dir.is_dir():
                continue
            for path in src_dir.glob("*.py"):
                content = path.read_text(encoding="utf-8", errors="ignore")
                if re.search(r"\bimport\s+sqlite3\b", content) or re.search(r"\bfrom\s+sqlite3\b", content):
                    return
        raise AssertionError("No Python file in /app or /app/src imports sqlite3")

    def test_django_dependency(self) -> None:
        """server.py uses Django."""
        assert SERVER_FILE.exists()
        content = SERVER_FILE.read_text(encoding="utf-8", errors="ignore")
        assert re.search(r"\bfrom\s+django\b", content) or re.search(r"\bimport\s+django\b", content), (
            "server.py must use Django (import django or from django.* import …)"
        )

    def test_engine_rejects_ships_touching_diagonally(self, server) -> None:
        """Engine rejects ship placements that touch another ship diagonally."""
        touching_fleet = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 1, "col": 1, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        proc = _run_engine(
            "g = ge.create_game()\n"
            "try:\n"
            f"    ge.place_ships(g['id'], 'p1', {json.dumps(touching_fleet)})\n"
            "    raise SystemExit(1)\n"
            "except SystemExit:\n"
            "    raise\n"
            "except Exception:\n"
            "    print('caught')\n"
        )
        assert proc.returncode == 0, "Engine must reject ships that touch diagonally"
        assert "caught" in proc.stdout

    def test_engine_rejects_invalid_placements(self, server) -> None:
        """Engine rejects invalid placements, pre-ready shots, and duplicate shots."""
        fleet1 = json.dumps(_fleet_p1())
        fleet2 = json.dumps(_fleet_p2())
        overlap = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
            *_fleet_p1()[2:],
        ]
        proc = _run_engine(
            "g = ge.create_game()\n"
            "caught = False\n"
            "try:\n"
            "    ge.fire_shot(g['id'], 0, 0)\n"
            "except Exception:\n"
            "    caught = True\n"
            "if not caught:\n"
            "    print('pre-ready shot not rejected', file=__import__('sys').stderr)\n"
            "    raise SystemExit(1)\n"
            "caught = False\n"
            "try:\n"
            f"    ge.place_ships(g['id'], 'p1', {json.dumps(overlap)})\n"
            "except Exception:\n"
            "    caught = True\n"
            "if not caught:\n"
            "    print('overlap not rejected', file=__import__('sys').stderr)\n"
            "    raise SystemExit(1)\n"
            "g2 = ge.create_game()\n"
            f"ge.place_ships(g2['id'], 'p1', {fleet1})\n"
            f"ge.place_ships(g2['id'], 'p2', {fleet2})\n"
            "ge.fire_shot(g2['id'], 0, 0)\n"
            "ge.fire_shot(g2['id'], 9, 9)\n"
            "caught = False\n"
            "try:\n"
            "    ge.fire_shot(g2['id'], 0, 0)\n"
            "except Exception:\n"
            "    caught = True\n"
            "if not caught:\n"
            "    print('duplicate shot not rejected', file=__import__('sys').stderr)\n"
            "    raise SystemExit(1)\n"
            "print('ok')\n"
        )
        assert proc.returncode == 0, f"Invalid placements test failed: {proc.stderr}"

    def test_engine_rejects_wrong_fleet_length_multiset(self, server) -> None:
        """Engine rejects fleets whose ship lengths are not exactly 5, 4, 3, 3, 2."""
        bad_fleet = [*_fleet_p1()[:4], {"row": 8, "col": 0, "length": 4, "orientation": "horizontal"}]
        proc = _run_engine(
            "g = ge.create_game()\n"
            "caught = False\n"
            "try:\n"
            f"    ge.place_ships(g['id'], 'p1', {json.dumps(bad_fleet)})\n"
            "except Exception:\n"
            "    caught = True\n"
            "if not caught:\n"
            "    raise SystemExit(1)\n"
            "print('ok')\n"
        )
        assert proc.returncode == 0, f"Fleet length multiset enforcement failed: {proc.stderr}"

    def test_engine_accepts_reordered_fleet_entries(self, server) -> None:
        """Engine accepts the same valid placements when the five ships are listed in a different order."""
        p1 = _fleet_p1()
        reordered = [p1[1], p1[3], p1[0], p1[4], p1[2]]
        proc = _run_engine(
            "g = ge.create_game()\n"
            "try:\n"
            f"    ge.place_ships(g['id'], 'p1', {json.dumps(reordered)})\n"
            "    print('ok')\n"
            "except Exception as e:\n"
            "    print(str(e), file=__import__('sys').stderr)\n"
            "    raise SystemExit(1)\n"
        )
        assert proc.returncode == 0, f"Reordered fleet should be accepted: {proc.stderr}"

    def test_engine_10x10_bounds(self, server) -> None:
        """Engine accepts 0..9 and rejects row/col 10."""
        alt_p2 = [
            {"row": 0, "col": 5, "length": 5, "orientation": "vertical"},
            {"row": 1, "col": 7, "length": 4, "orientation": "vertical"},
            {"row": 6, "col": 5, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 7, "length": 3, "orientation": "vertical"},
            {"row": 9, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        proc = _run_engine(
            "g = ge.create_game()\n"
            f"ge.place_ships(g['id'], 'p1', {json.dumps(_fleet_p1())})\n"
            f"ge.place_ships(g['id'], 'p2', {json.dumps(alt_p2)})\n"
            "shot = ge.fire_shot(g['id'], 0, 9)\n"
            "if shot.get('result') not in ('hit', 'miss', 'sink'): raise SystemExit(1)\n"
            "caught = False\n"
            "try:\n"
            "    ge.fire_shot(g['id'], 10, 0)\n"
            "except Exception:\n"
            "    caught = True\n"
            "if not caught: raise SystemExit(1)\n"
            "print('ok')\n"
        )
        assert proc.returncode == 0, f"10x10 bounds test failed: {proc.stderr}"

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
        first = hist[0]
        assert first["shooterId"] == p1_id, "first history entry must record p1 as shooter"
        assert first["row"] == 0 and first["col"] == 6, (
            "first history entry must record the actual (row, col) shot, not placeholder values"
        )
        assert first["result"] in ("hit", "miss", "sink")
        p1_shooter_entries = [h for h in hist if h.get("shooterId") == p1_id]
        p2_shooter_entries = [h for h in hist if h.get("shooterId") == p2_id]
        assert len(p1_shooter_entries) >= 1, "history must contain at least one p1 shot"
        assert len(p2_shooter_entries) >= 1, "history must contain at least one p2 shot"
        for entry in hist:
            assert 0 <= entry["row"] <= 9 and 0 <= entry["col"] <= 9
            assert entry["result"] in ("hit", "miss", "sink")
        p2_recorded_misses = {(h["row"], h["col"]) for h in p2_shooter_entries}
        assert (9, 9) in p2_recorded_misses, (
            "history must persist real (row, col) values for p2 shots, not generic placeholders"
        )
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

    def test_post_games_includes_player_id(self, server) -> None:
        """POST /games returns JSON with gameId, playerId, and status waiting."""
        p1 = _register_player(API_BASE, "PostGames-Player")
        r = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert r.status_code == 201, f"POST /games must return 201, got {r.status_code}: {r.text}"
        body = r.json()
        assert "gameId" in body and body["gameId"], f"Response must include gameId: {body}"
        assert "playerId" in body and body["playerId"] == p1, f"Response must echo creator playerId: {body}"
        assert body.get("status") == "waiting", f"Response must have status waiting: {body}"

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

    def test_db_initialized_before_any_api_request(self) -> None:
        """DB and tables exist on server startup before first HTTP call."""
        port = 5102
        proc = subprocess.Popen(
            SERVER_CMD,
            cwd="/app",
            env={"PORT": str(port), **os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            deadline = time.time() + 15.0
            while time.time() < deadline:
                if os.path.exists("/app/data/games.db"):
                    conn = sqlite3.connect("file:/app/data/games.db?mode=ro", uri=True)
                    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                    conn.close()
                    if {"players", "games", "shots", "scores"}.issubset(tables):
                        return
                time.sleep(0.3)
            raise AssertionError("DB not initialized on startup")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                pass

    def test_python_dependencies_pinned(self) -> None:
        """Python dependencies use exact PEP 440 == versions (no >= or ranges)."""
        req = Path("/app/requirements.txt")
        if not req.exists():
            pytest.skip("No /app/requirements.txt present")
        for raw in req.read_text(encoding="utf-8").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            if line.startswith("-"):
                continue
            assert "==" in line, f"requirements.txt entry {line!r} must use exact == pin"
            for forbidden in (">=", "<=", "~=", "!=", ">", "<"):
                assert forbidden not in line.replace("==", ""), (
                    f"requirements.txt entry {line!r} must not use {forbidden} (use == only)"
                )

    def test_server_respects_port_override(self) -> None:
        """Server starts on overridden PORT."""
        proc = subprocess.Popen(
            SERVER_CMD,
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
        """server.py startup config binds Django to host 0.0.0.0."""
        assert SERVER_FILE.exists()
        content = SERVER_FILE.read_text(encoding="utf-8", errors="ignore")
        assert "0.0.0.0" in content, (
            "Server must bind Django to 0.0.0.0 (e.g., runserver 0.0.0.0:PORT or call_command with addrport)"
        )

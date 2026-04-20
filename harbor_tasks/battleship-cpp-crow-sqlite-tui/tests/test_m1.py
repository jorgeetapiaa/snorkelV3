"""Tests for milestone 1. Run alone with: pytest tests/test_m1.py"""

import json
import os
import shutil
import sqlite3
import subprocess
import time
from pathlib import Path

import httpx
import pytest

from conftest import (
    API_BASE,
    SERVER_BIN,
    SERVER_CMD,
    _engine_paths,
    _fleet_p1,
    _fleet_p2,
    _register_player,
    _wait_for_server,
)


class TestMilestone1:
    """Milestone 1: Game engine + Crow API + SQLite."""

    def test_game_engine_files_exist(self) -> None:
        """Game engine header and source files exist at required locations."""
        hpp, cpp = _engine_paths()
        assert hpp.exists(), f"Expected engine header at {hpp}"
        assert cpp.exists(), f"Expected engine source at {cpp}"

    def test_server_binary_exists(self) -> None:
        """Server binary exists at /app/server."""
        assert SERVER_BIN.exists(), f"Expected server binary at {SERVER_BIN}"

    def test_makefile_exists(self) -> None:
        """Makefile exists at /app/Makefile for building C++ binaries."""
        assert Path("/app/Makefile").exists(), "Expected Makefile at /app/Makefile"

    def test_makefile_actually_builds_server(self, tmp_path) -> None:
        """`make` from /app rebuilds /app/server from src/server.cpp."""
        if not Path("/app/Makefile").exists():
            pytest.skip("No Makefile at /app/Makefile")

        backup = tmp_path / "server.bak"
        if SERVER_BIN.exists():
            shutil.copy2(SERVER_BIN, backup)
            SERVER_BIN.unlink()

        try:
            result = subprocess.run(
                ["make", "-C", "/app", "server"],
                capture_output=True,
                text=True,
                timeout=180,
            )
            assert result.returncode == 0, (
                f"`make -C /app server` failed (exit {result.returncode}).\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
            )
            assert SERVER_BIN.exists(), "Makefile did not produce /app/server"
            assert os.access(SERVER_BIN, os.X_OK), "/app/server is not executable"
        finally:
            if not SERVER_BIN.exists() and backup.exists():
                shutil.copy2(backup, SERVER_BIN)
                os.chmod(SERVER_BIN, 0o755)

    def test_server_listens_on_5000_when_port_env_unset(self) -> None:
        """Server binds to default port 5000 when PORT is not set."""
        if not SERVER_BIN.exists():
            pytest.skip(f"Expected server binary not found: {SERVER_BIN}")
        env = {k: v for k, v in os.environ.items() if k != "PORT"}
        proc = subprocess.Popen(
            SERVER_CMD,
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert _wait_for_server("http://127.0.0.1:5000"), (
                "Server must accept HTTP on 5000 when PORT is unset"
            )
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                proc.kill()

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

    def test_crow_dependency(self) -> None:
        """Server uses Crow HTTP framework."""
        src = Path("/app/src/server.cpp")
        assert src.exists(), "Expected server source at /app/src/server.cpp"
        content = src.read_text(encoding="utf-8", errors="ignore")
        assert "crow" in content.lower(), "server.cpp must use Crow (include crow.h or similar)"

    def test_server_links_libsqlite3(self) -> None:
        """/app/server depends on the sqlite3 C library at the binary level."""
        if not SERVER_BIN.exists():
            pytest.fail(f"Expected server binary not found: {SERVER_BIN}")

        ldd = subprocess.run(
            ["ldd", str(SERVER_BIN)],
            capture_output=True,
            text=True,
            timeout=15,
        )
        ldd_output = (ldd.stdout or "") + (ldd.stderr or "")

        if "libsqlite3" in ldd_output:
            return

        if "not a dynamic executable" in ldd_output or ldd.returncode != 0:
            nm = subprocess.run(
                ["nm", "-D", "--defined-only", str(SERVER_BIN)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            symbols = (nm.stdout or "") + (nm.stderr or "")
            if not symbols.strip() or "no symbols" in symbols.lower():
                nm = subprocess.run(
                    ["nm", str(SERVER_BIN)],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                symbols = (nm.stdout or "") + (nm.stderr or "")
            if "sqlite3_" in symbols:
                return

        raise AssertionError(
            "/app/server does not depend on libsqlite3. The server must rely on the "
            "libsqlite3 C API for persistence (per /app/engine-contract.md). "
            f"ldd output:\n{ldd_output}"
        )

    def test_engine_rejects_ships_touching_diagonally(self, server) -> None:
        """Engine rejects ship placements that touch another ship diagonally."""
        p1_id = _register_player(API_BASE, "Touch-A")
        p2_id = _register_player(API_BASE, "Touch-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_id = game.json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        touching_fleet = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 1, "col": 1, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": touching_fleet}, timeout=4.0)
        assert r.status_code == 400, "Engine must reject ships that touch diagonally"

    def test_engine_rejects_invalid_placements(self, server) -> None:
        """Engine rejects invalid placements, pre-ready shots, and duplicate shots."""
        p1_id = _register_player(API_BASE, "Invalid-A")
        p2_id = _register_player(API_BASE, "Invalid-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_id = game.json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        r_shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": 0, "col": 0}, timeout=4.0)
        assert r_shot.status_code == 400
        overlap_fleet = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
            *_fleet_p1()[2:],
        ]
        r_place = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": overlap_fleet}, timeout=4.0)
        assert r_place.status_code == 400
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": _fleet_p2()}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": 0, "col": 0}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": 9, "col": 9}, timeout=4.0)
        r_dup = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": 0, "col": 0}, timeout=4.0)
        assert r_dup.status_code == 400

    def test_engine_rejects_wrong_fleet_length_multiset(self, server) -> None:
        """Engine rejects fleets whose ship lengths are not exactly 5, 4, 3, 3, 2."""
        p1_id = _register_player(API_BASE, "Fleet-A")
        p2_id = _register_player(API_BASE, "Fleet-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_id = game.json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        bad_fleet = [*_fleet_p1()[:4], {"row": 8, "col": 0, "length": 4, "orientation": "horizontal"}]
        r = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": bad_fleet}, timeout=4.0)
        assert r.status_code == 400

    def test_engine_accepts_reordered_fleet_entries(self, server) -> None:
        """Engine accepts the same valid placements when the five ships are listed in a different order."""
        p1_id = _register_player(API_BASE, "Reorder-A")
        p2_id = _register_player(API_BASE, "Reorder-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_id = game.json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        p1 = _fleet_p1()
        reordered = [p1[1], p1[3], p1[0], p1[4], p1[2]]
        r = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": reordered}, timeout=4.0)
        assert r.status_code == 200, f"Reordered fleet should be accepted, got {r.status_code}: {r.text}"

    def test_engine_10x10_bounds(self, server) -> None:
        """Engine accepts 0..9 and rejects row/col 10."""
        p1_id = _register_player(API_BASE, "Bounds-A")
        p2_id = _register_player(API_BASE, "Bounds-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_id = game.json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        fleet_p2_alt = [
            {"row": 0, "col": 5, "length": 5, "orientation": "vertical"},
            {"row": 1, "col": 7, "length": 4, "orientation": "vertical"},
            {"row": 6, "col": 5, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 7, "length": 3, "orientation": "vertical"},
            {"row": 9, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": fleet_p2_alt}, timeout=4.0)
        r_ok = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": 0, "col": 9}, timeout=4.0)
        assert r_ok.status_code == 200
        assert r_ok.json().get("result") in ("hit", "miss", "sink")
        httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": 9, "col": 9}, timeout=4.0)
        r_bad = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": 10, "col": 0}, timeout=4.0)
        assert r_bad.status_code == 400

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
        r = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": overlapping}, timeout=4.0)
        assert r.status_code == 400, f"Overlapping ships must return 400, got {r.status_code}"
        out_of_bounds = [
            {"row": 0, "col": 8, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r2 = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": out_of_bounds}, timeout=4.0)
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

    def test_npm_dependencies_pinned(self) -> None:
        """npm dependencies use exact versions (no ^ or ~)."""
        pkg = Path("/app/package.json")
        if not pkg.exists():
            pytest.skip("No package.json in /app")
        data = json.loads(pkg.read_text())
        deps = data.get("dependencies", {})
        for name, ver in deps.items():
            assert "~" not in str(ver) and "^" not in str(ver), (
                f"npm dependency {name} must be pinned (no ^ or ~): got {ver}"
            )

    def test_gameplay_persisted_to_sqlite(self, server) -> None:
        """Played games, shots, and score updates are written to /app/data/games.db (not just kept in memory)."""
        p1_id = _register_player(API_BASE, "PersistCheck-A")
        p2_id = _register_player(API_BASE, "PersistCheck-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert create.status_code == 201
        game_id = create.json()["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        p2_cells = [(0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (1, 8), (2, 8), (3, 8), (4, 8), (6, 6), (7, 6), (8, 6), (6, 8), (7, 8), (8, 8), (8, 1), (8, 2)]
        p2_miss = [(9, 9), (9, 8), (9, 7), (9, 6), (9, 5), (9, 4), (9, 3), (9, 2), (9, 1), (7, 9), (6, 9), (5, 9), (4, 9), (3, 9), (2, 9), (1, 9), (0, 9)]
        p1_won = False
        for idx, (row, col) in enumerate(p2_cells):
            shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": row, "col": col}, timeout=4.0)
            assert shot.status_code == 200
            data = shot.json()
            if data.get("gameOver"):
                p1_won = data.get("winner") == p1_id
                break
            mr, mc = p2_miss[idx]
            assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2_id, "row": mr, "col": mc}, timeout=4.0).status_code == 200
        assert p1_won, "demo game must end with player 1 winning"

        conn = sqlite3.connect("file:/app/data/games.db?mode=ro", uri=True)
        try:
            game_row = conn.execute(
                "SELECT player1_id, player2_id, state FROM games WHERE id = ?",
                (game_id,),
            ).fetchone()
            assert game_row is not None, "games table must contain the played game (state must be persisted to SQLite, not memory)"
            assert game_row[0] == p1_id, f"games.player1_id must equal {p1_id}, got {game_row[0]!r}"
            assert game_row[1] == p2_id, f"games.player2_id must equal {p2_id}, got {game_row[1]!r}"
            assert game_row[2] == "finished", f"games.state must be 'finished' after winning shot, got {game_row[2]!r}"

            shot_count = conn.execute(
                "SELECT COUNT(*) FROM shots WHERE game_id = ?",
                (game_id,),
            ).fetchone()[0]
            assert shot_count >= 17, (
                f"shots table must record every shot fired during the API game, got {shot_count} rows for game_id {game_id}"
            )
            distinct_shooters = {
                row[0]
                for row in conn.execute(
                    "SELECT DISTINCT shooter_id FROM shots WHERE game_id = ?",
                    (game_id,),
                ).fetchall()
            }
            assert {p1_id, p2_id}.issubset(distinct_shooters), (
                f"shots table must record both players as shooters, got {distinct_shooters!r}"
            )
            allowed_results = {"hit", "miss", "sink"}
            shot_results = {
                row[0]
                for row in conn.execute(
                    "SELECT DISTINCT result FROM shots WHERE game_id = ?",
                    (game_id,),
                ).fetchall()
            }
            assert shot_results.issubset(allowed_results), (
                f"shots.result values must be hit/miss/sink, got {shot_results!r}"
            )

            winner_score = conn.execute(
                "SELECT wins, total_games FROM scores WHERE player_id = ?",
                (p1_id,),
            ).fetchone()
            loser_score = conn.execute(
                "SELECT wins, total_games FROM scores WHERE player_id = ?",
                (p2_id,),
            ).fetchone()
            assert winner_score is not None, "scores row for the winner must be persisted in SQLite"
            assert loser_score is not None, "scores row for the loser must be persisted in SQLite"
            assert winner_score[0] >= 1, f"winner wins column must be >=1, got {winner_score[0]}"
            assert winner_score[1] >= 1, f"winner total_games column must be >=1, got {winner_score[1]}"
            assert loser_score[1] >= 1, f"loser total_games column must be >=1, got {loser_score[1]}"
        finally:
            conn.close()

    def test_server_binds_to_all_interfaces(self) -> None:
        """Server listens on 0.0.0.0 for the configured PORT."""
        port = 5124
        proc = subprocess.Popen(
            SERVER_CMD,
            cwd="/app",
            env={"PORT": str(port), **os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert _wait_for_server(f"http://127.0.0.1:{port}")
            port_hex = f"{port:04X}"
            deadline = time.time() + 4.0
            found = False
            while time.time() < deadline and not found:
                for proc_net in ("/proc/net/tcp", "/proc/net/tcp6"):
                    if not Path(proc_net).exists():
                        continue
                    lines = Path(proc_net).read_text(encoding="utf-8", errors="ignore").splitlines()[1:]
                    for line in lines:
                        parts = line.split()
                        if len(parts) < 4:
                            continue
                        local = parts[1]
                        state = parts[3]
                        if ":" not in local:
                            continue
                        local_ip, local_port = local.split(":", 1)
                        if local_port.upper() == port_hex and state == "0A":
                            if proc_net.endswith("tcp") and local_ip == "00000000":
                                found = True
                                break
                            if proc_net.endswith("tcp6") and local_ip == "00000000000000000000000000000000":
                                found = True
                                break
                    if found:
                        break
                if not found:
                    time.sleep(0.2)
            assert found, "Server must bind on 0.0.0.0 (or IPv6 ::) for PORT"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                proc.kill()

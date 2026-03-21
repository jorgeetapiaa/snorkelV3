"""Tests for milestone 1. Run alone with: pytest tests/test_milestone_1.py"""

import os
import sqlite3
import subprocess
import time
from pathlib import Path

import httpx
import pytest

from conftest import (
    API_BASE,
    SERVER_BIN,
    _engine_path,
    _fleet_p1,
    _fleet_p2,
    _register_player,
    _wait_for_server,
)


class TestMilestone1:
    """Milestone 1: Game engine + Go HTTP API + SQLite."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert _engine_path().exists(), "Expected /app/game_engine.go or /app/engine/game.go"

    def test_game_engine_exports_and_smoke_flow(self, server) -> None:
        """Engine CreateGame/PlaceShips/FireShot work via API (basic flow)."""
        p1_id = _register_player(API_BASE, "Smoke-A")
        p2_id = _register_player(API_BASE, "Smoke-B")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_id = game.json()["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": 0, "col": 0}, timeout=4.0)
        assert shot.status_code == 200
        data = shot.json()
        assert data.get("result") in ("hit", "miss", "sink")
        assert "gameOver" in data and "winner" in data
        assert isinstance(data["gameOver"], bool)

    def test_engine_accepts_arbitrary_player_ids(self, server) -> None:
        """Engine accepts arbitrary string player IDs via API."""
        p1_id = _register_player(API_BASE, "alice")
        p2_id = _register_player(API_BASE, "bob")
        game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        game_id = game.json()["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2_id, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1_id, "row": 0, "col": 0}, timeout=4.0)
        assert shot.status_code == 200
        assert shot.json().get("result") in ("hit", "miss", "sink")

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

    def test_uses_sqlite(self) -> None:
        """Application uses SQLite for persistence."""
        for path in [Path("/app/db/db.go"), Path("/app/go.mod")]:
            if path.exists():
                content = path.read_text(encoding="utf-8", errors="ignore")
                if "sqlite" in content.lower():
                    return
        raise AssertionError("No db.go or go.mod with sqlite found")

    def test_http_server(self, server) -> None:
        """Server binary exists and responds to /health."""
        assert SERVER_BIN.exists()
        r = httpx.get(f"{API_BASE}/health", timeout=2.0)
        assert r.status_code == 200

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

    def test_engine_enforces_fleet_lengths(self, server) -> None:
        """Engine rejects incorrect fleet lengths and order."""
        for bad_fleet in [
            [_fleet_p1()[0], _fleet_p1()[1], _fleet_p1()[2], _fleet_p1()[3], {"row": 8, "col": 0, "length": 4, "orientation": "horizontal"}],
            [{"row": 0, "col": 0, "length": 4, "orientation": "horizontal"}, {"row": 2, "col": 0, "length": 5, "orientation": "horizontal"}, *_fleet_p1()[2:]],
        ]:
            p1_id = _register_player(API_BASE, "Fleet-A")
            p2_id = _register_player(API_BASE, "Fleet-B")
            game = httpx.post(f"{API_BASE}/games", json={"playerId": p1_id}, timeout=4.0)
            assert game.status_code == 201
            game_id = game.json()["gameId"]
            httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
            r = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1_id, "ships": bad_fleet}, timeout=4.0)
            assert r.status_code == 400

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
        game_id = game.json()["gameId"]
        join = httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        assert join.status_code == 200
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
        hist = history.json().get("history", [])
        assert len(hist) >= 1
        assert all(k in hist[0] for k in ("shooterId", "row", "col", "result"))
        scores = httpx.get(f"{API_BASE}/scores", timeout=4.0)
        assert scores.status_code == 200
        by_id = {r["playerId"]: r for r in scores.json().get("scores", []) if "playerId" in r}
        assert p1_id in by_id and p2_id in by_id
        assert by_id[p1_id]["wins"] >= 1
        assert by_id[p1_id]["totalGames"] >= 1, "Winner must have totalGames incremented"
        assert by_id[p2_id]["totalGames"] >= 1, "Loser must have totalGames incremented"

    def test_get_games_returns_player1id_player2id(self, server) -> None:
        """GET /games/:gameId returns player1Id and player2Id fields."""
        p1 = _register_player(API_BASE, "GetGames-A")
        p2 = _register_player(API_BASE, "GetGames-B")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        r = httpx.get(f"{API_BASE}/games/{game_id}", timeout=4.0)
        assert r.status_code == 200
        data = r.json()
        assert "player1Id" in data, "GET /games must include player1Id"
        assert "player2Id" in data, "GET /games must include player2Id"
        assert data["player1Id"] == p1
        assert data["player2Id"] == p2

    def test_api_responses_are_json(self, server) -> None:
        """All API responses return JSON with Content-Type application/json."""
        p1 = _register_player(API_BASE, "JsonCheck-A")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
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
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p3}, timeout=4.0).status_code in (400, 404)

    def test_duplicate_shot_returns_400(self, server) -> None:
        """Shooting the same cell again returns 400; turn does not advance."""
        p1 = _register_player(API_BASE, "Dup-A")
        p2 = _register_player(API_BASE, "Dup-B")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0)
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 0, "col": 6}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 9}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 1, "col": 6}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 9}, timeout=4.0).status_code == 400
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 9, "col": 8}, timeout=4.0).status_code == 200

    def test_db_initialized_before_any_api_request(self) -> None:
        """DB and tables exist on server startup before first HTTP call."""
        port = 5102
        proc = subprocess.Popen(
            [str(SERVER_BIN)],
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

    def test_go_dependencies_pinned(self) -> None:
        """Go module dependencies use exact versions (no floating)."""
        gomod = Path("/app/go.mod")
        if gomod.exists():
            content = gomod.read_text()
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("require "):
                    continue
                if "require" in line:
                    assert " v" in line or " => " in line, "go.mod require should have version"
            return
        pytest.skip("No go.mod in /app")

    def test_server_respects_port_override(self) -> None:
        """Server starts on overridden PORT."""
        proc = subprocess.Popen(
            [str(SERVER_BIN)],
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

    def test_server_binds_to_all_interfaces(self) -> None:
        """Server listens on 0.0.0.0 for the configured PORT."""
        port = 5124
        proc = subprocess.Popen(
            [str(SERVER_BIN)],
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

    def test_startup_db_initialization_is_idempotent(self) -> None:
        """Startup DB initialization is idempotent across restarts."""
        port = 5125
        first = subprocess.Popen(
            [str(SERVER_BIN)],
            cwd="/app",
            env={"PORT": str(port), **os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert _wait_for_server(f"http://127.0.0.1:{port}")
            marker_name = "Idempotent-Marker"
            marker_id = _register_player(f"http://127.0.0.1:{port}", marker_name)
            assert marker_id
        finally:
            first.terminate()
            try:
                first.wait(timeout=2)
            except Exception:
                first.kill()

        second = subprocess.Popen(
            [str(SERVER_BIN)],
            cwd="/app",
            env={"PORT": str(port), **os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert _wait_for_server(f"http://127.0.0.1:{port}")
            conn = sqlite3.connect("/app/data/games.db")
            try:
                tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                assert {"players", "games", "shots", "scores"}.issubset(tables)
                marker_count = conn.execute("SELECT COUNT(*) FROM players WHERE name = ?", (marker_name,)).fetchone()[0]
                assert marker_count >= 1, "Restart must not drop or recreate tables destructively"
            finally:
                conn.close()
        finally:
            second.terminate()
            try:
                second.wait(timeout=2)
            except Exception:
                second.kill()

    def test_shots_wrong_turn_returns_400(self, server) -> None:
        """POST /games/:gameId/shots enforces turn order with 400 on wrong-turn."""
        p1 = _register_player(API_BASE, "Turn-A")
        p2 = _register_player(API_BASE, "Turn-B")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        first = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 0, "col": 6}, timeout=4.0)
        assert first.status_code == 200
        wrong_turn = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 1, "col": 6}, timeout=4.0)
        assert wrong_turn.status_code == 400

    def test_place_rejects_out_of_bounds_ship(self, server) -> None:
        """POST /games/:gameId/place rejects ships that exceed 10x10 bounds."""
        p1 = _register_player(API_BASE, "OutBounds-A")
        p2 = _register_player(API_BASE, "OutBounds-B")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200
        out_of_bounds = [
            {"row": 0, "col": 7, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": out_of_bounds}, timeout=4.0)
        assert r.status_code == 400

    def test_400_responses_are_json(self, server) -> None:
        """Representative 400 API errors return JSON Content-Type."""
        p1 = _register_player(API_BASE, "ErrJson-A")
        p2 = _register_player(API_BASE, "ErrJson-B")
        game_id = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        assert httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0).status_code == 200

        bad_place = [
            {"row": 0, "col": 7, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r_place = httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": bad_place}, timeout=4.0)
        assert r_place.status_code == 400
        assert "application/json" in r_place.headers.get("content-type", "").lower()
        r_place.json()

        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0).status_code == 200
        assert httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 0, "col": 6}, timeout=4.0).status_code == 200

        r_wrong_turn = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p1, "row": 1, "col": 6}, timeout=4.0)
        assert r_wrong_turn.status_code == 400
        assert "application/json" in r_wrong_turn.headers.get("content-type", "").lower()
        r_wrong_turn.json()

        r_oob_shot = httpx.post(f"{API_BASE}/games/{game_id}/shots", json={"playerId": p2, "row": 10, "col": 0}, timeout=4.0)
        assert r_oob_shot.status_code == 400
        assert "application/json" in r_oob_shot.headers.get("content-type", "").lower()
        r_oob_shot.json()

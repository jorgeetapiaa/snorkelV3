"""Tests for milestone 1. Run alone with: pytest tests/test_m1.py"""

import os
import re
import sqlite3
import subprocess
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


GO_MOD = Path("/app/go.mod")
SERVER_SRC_DIR = Path("/app/cmd/server")


def _read_go_mod() -> str:
    return GO_MOD.read_text(encoding="utf-8") if GO_MOD.exists() else ""


def _server_sources() -> list[Path]:
    out: list[Path] = []
    if SERVER_SRC_DIR.is_dir():
        out.extend(SERVER_SRC_DIR.glob("*.go"))
    return out


class TestMilestone1:
    """Milestone 1: Game engine + chi server + SQLite."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine source file exists at required location."""
        assert _engine_path().exists(), "Expected /app/engine/engine.go or /app/internal/engine/engine.go"

    def test_server_listens_on_5000_when_port_env_unset(self) -> None:
        """Server binds to default port 5000 when PORT is not set."""
        if not SERVER_FILE.exists():
            pytest.skip(f"Expected server binary not found: {SERVER_FILE}")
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

    def test_uses_mattn_sqlite3(self) -> None:
        """Application uses github.com/mattn/go-sqlite3 for persistence."""
        assert "github.com/mattn/go-sqlite3" in _read_go_mod(), (
            "go.mod must require github.com/mattn/go-sqlite3"
        )

    def test_chi_dependency(self) -> None:
        """server uses github.com/go-chi/chi."""
        mod = _read_go_mod()
        assert "github.com/go-chi/chi" in mod, "go.mod must require github.com/go-chi/chi"
        srcs = _server_sources()
        assert srcs, f"No Go source files under {SERVER_SRC_DIR}"
        joined = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in srcs)
        assert "github.com/go-chi/chi" in joined, "cmd/server sources must import go-chi/chi"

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
        """POST /games/:gameId/place returns 400 for overlapping, out-of-bounds, diagonally touching, or wrong-multiset fleets."""
        p1 = _register_player(API_BASE, "BadPlace-A")
        p2 = _register_player(API_BASE, "BadPlace-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        assert create.status_code == 201
        game_id = create.json()["gameId"]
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
        diagonal = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 1, "col": 5, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r3 = httpx.post(
            f"{API_BASE}/games/{game_id}/place",
            json={"playerId": p1, "ships": diagonal},
            timeout=4.0,
        )
        assert r3.status_code == 400, f"Diagonally touching ships must return 400, got {r3.status_code}"
        wrong_multiset = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 4, "orientation": "horizontal"},
        ]
        r4 = httpx.post(
            f"{API_BASE}/games/{game_id}/place",
            json={"playerId": p1, "ships": wrong_multiset},
            timeout=4.0,
        )
        assert r4.status_code == 400, f"Wrong fleet multiset must return 400, got {r4.status_code}"

    def test_api_accepts_reordered_fleet(self, server) -> None:
        """POST /games/:gameId/place accepts the same valid fleet listed in a different order."""
        p1 = _register_player(API_BASE, "Reorder-A")
        p2 = _register_player(API_BASE, "Reorder-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        game_id = create.json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        f = _fleet_p1()
        reordered = [f[1], f[3], f[0], f[4], f[2]]
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/place",
            json={"playerId": p1, "ships": reordered},
            timeout=4.0,
        )
        assert r.status_code == 200, f"Reordered fleet should be accepted, got {r.status_code}: {r.text}"

    def test_shot_out_of_bounds_returns_400(self, server) -> None:
        """POST /games/:gameId/shots returns 400 for row/col outside 0..9."""
        p1 = _register_player(API_BASE, "Bounds-A")
        p2 = _register_player(API_BASE, "Bounds-B")
        create = httpx.post(f"{API_BASE}/games", json={"playerId": p1}, timeout=4.0)
        game_id = create.json()["gameId"]
        httpx.post(f"{API_BASE}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p1, "ships": _fleet_p1()}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/place", json={"playerId": p2, "ships": _fleet_p2()}, timeout=4.0)
        bad = httpx.post(
            f"{API_BASE}/games/{game_id}/shots",
            json={"playerId": p1, "row": 10, "col": 0},
            timeout=4.0,
        )
        assert bad.status_code == 400, f"Out-of-bounds shot must return 400, got {bad.status_code}"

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

    def test_go_dependencies_pinned(self) -> None:
        """Go module dependencies use exact versions (no latest, no wildcards)."""
        mod = _read_go_mod()
        if not mod:
            pytest.skip("No /app/go.mod present")
        require_lines: list[str] = []
        in_block = False
        for raw in mod.splitlines():
            line = raw.strip()
            if line.startswith("require ("):
                in_block = True
                continue
            if in_block and line == ")":
                in_block = False
                continue
            if in_block and line:
                require_lines.append(line)
            elif line.startswith("require "):
                require_lines.append(line.removeprefix("require ").strip())
        assert require_lines, "go.mod must declare at least one require entry"
        for entry in require_lines:
            entry_no_comment = entry.split("//", 1)[0].strip()
            if not entry_no_comment:
                continue
            parts = entry_no_comment.split()
            assert len(parts) >= 2, f"unexpected go.mod require entry: {entry!r}"
            module, version = parts[0], parts[1]
            assert version != "latest", f"{module} must not use 'latest'"
            assert "*" not in version, f"{module} must not use a wildcard version"
            assert re.match(r"^v\d+\.\d+\.\d+", version), (
                f"{module} version {version!r} must be exact semver (vMAJOR.MINOR.PATCH)"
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
        """Server source under /app/cmd/server binds chi to host 0.0.0.0."""
        srcs = _server_sources()
        assert srcs, f"No Go source files under {SERVER_SRC_DIR}"
        joined = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in srcs)
        assert "0.0.0.0" in joined, "Server must bind chi to 0.0.0.0 (e.g., http.ListenAndServe(\"0.0.0.0:\"+port, r))"

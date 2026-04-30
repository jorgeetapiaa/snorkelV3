"""Tests for milestone 1. Run alone with: pytest tests/test_m1.py"""

import os
import sqlite3
import subprocess
import time
from pathlib import Path

import httpx
import pytest

from conftest import (
    API_BASE,
    ENGINE_JAR,
    SERVER_CMD,
    SERVER_FILE,
    _fleet_p1,
    _fleet_p2,
    _register_player,
    _wait_for_server,
    run_jshell,
)


class TestMilestone1:
    """Milestone 1: Game engine + Javalin API + SQLite."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine source exists at com/battleship/GameEngine.java."""
        p = Path("/app/src/main/java/com/battleship/GameEngine.java")
        assert p.exists(), f"Expected GameEngine at {p}"

    def test_create_game_returns_id_key(self) -> None:
        """createGame return map includes non-empty id."""
        assert ENGINE_JAR.exists(), f"Packaged JAR required: {ENGINE_JAR}"
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            var g = GameEngine.createGame();
            if (g == null || !g.containsKey("id") || g.get("id") == null
                || String.valueOf(g.get("id")).isEmpty()) {
                throw new RuntimeException("createGame must return a map with non-empty id");
            }
            System.out.print("OK");
            """
        )
        assert proc.returncode == 0, f"jshell failed: {proc.stderr!r} {proc.stdout!r}"
        assert "OK" in proc.stdout

    def test_game_engine_exports_and_smoke_flow(self) -> None:
        """Engine createGame/placeShips/fireShot run a basic flow."""
        assert ENGINE_JAR.exists(), f"Packaged JAR required: {ENGINE_JAR}"
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            import java.util.*;
            var g = GameEngine.createGame();
            String id = String.valueOf(g.get("id"));
            var p1 = List.of(
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 2, "col", 0, "length", 4, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal")
            );
            var p2 = List.of(
                Map.of("row", 0, "col", 6, "length", 5, "orientation", "vertical"),
                Map.of("row", 1, "col", 8, "length", 4, "orientation", "vertical"),
                Map.of("row", 6, "col", 6, "length", 3, "orientation", "vertical"),
                Map.of("row", 6, "col", 8, "length", 3, "orientation", "vertical"),
                Map.of("row", 8, "col", 1, "length", 2, "orientation", "horizontal")
            );
            GameEngine.placeShips(id, "p1", p1);
            GameEngine.placeShips(id, "p2", p2);
            var shot = GameEngine.fireShot(id, 0, 0);
            System.out.print("OK");
            """
        )
        assert proc.returncode == 0, f"Engine smoke flow failed: {proc.stderr!r} {proc.stdout!r}"
        assert "OK" in proc.stdout

    def test_engine_accepts_arbitrary_player_ids(self) -> None:
        """Engine accepts arbitrary string player IDs."""
        assert ENGINE_JAR.exists()
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            import java.util.*;
            var g = GameEngine.createGame();
            String id = String.valueOf(g.get("id"));
            var p1 = List.of(
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 2, "col", 0, "length", 4, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal")
            );
            var p2 = List.of(
                Map.of("row", 0, "col", 6, "length", 5, "orientation", "vertical"),
                Map.of("row", 1, "col", 8, "length", 4, "orientation", "vertical"),
                Map.of("row", 6, "col", 6, "length", 3, "orientation", "vertical"),
                Map.of("row", 6, "col", 8, "length", 3, "orientation", "vertical"),
                Map.of("row", 8, "col", 1, "length", 2, "orientation", "horizontal")
            );
            GameEngine.placeShips(id, "alice", p1);
            GameEngine.placeShips(id, "bob", p2);
            GameEngine.fireShot(id, 0, 0);
            System.out.print("OK");
            """
        )
        assert proc.returncode == 0, f"Arbitrary player IDs failed: {proc.stderr!r} {proc.stdout!r}"

    def test_server_listens_on_5000_when_port_env_unset(self) -> None:
        """Server binds to default port 5000 when PORT is not set."""
        if not SERVER_FILE.exists():
            pytest.skip(f"Expected server file not found: {SERVER_FILE}")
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

    def test_uses_jdbc_sqlite(self) -> None:
        """Application uses JDBC SQLite for persistence."""
        for java_dir in [Path("/app/src/main/java"), Path("/app/src")]:
            if not java_dir.is_dir():
                continue
            for path in java_dir.rglob("*.java"):
                content = path.read_text(encoding="utf-8", errors="ignore")
                if "jdbc:sqlite" in content or "sqlite-jdbc" in content:
                    return
        pom = Path("/app/pom.xml")
        if pom.exists() and "sqlite-jdbc" in pom.read_text(encoding="utf-8", errors="ignore"):
            return
        raise AssertionError("No Java file or pom.xml references JDBC SQLite")

    def test_javalin_dependency(self) -> None:
        """pom.xml declares a Javalin dependency."""
        pom = Path("/app/pom.xml")
        assert pom.exists()
        content = pom.read_text(encoding="utf-8", errors="ignore").lower()
        assert "javalin" in content, "pom.xml must declare a Javalin dependency"

    def test_engine_rejects_ships_touching_diagonally(self, server) -> None:
        """Engine rejects ship placements that touch another ship diagonally."""
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            import java.util.*;
            var g = GameEngine.createGame();
            String id = String.valueOf(g.get("id"));
            var fleet = List.of(
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 1, "col", 1, "length", 4, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal")
            );
            boolean caught = false;
            try { GameEngine.placeShips(id, "p1", fleet); } catch (IllegalArgumentException e) { caught = true; }
            if (!caught) throw new RuntimeException("diagonal touching ships must be rejected");
            System.out.print("caught");
            """
        )
        assert proc.returncode == 0, "Engine must reject ships that touch diagonally"
        assert "caught" in proc.stdout

    def test_engine_rejects_invalid_placements(self, server) -> None:
        """Engine rejects invalid placements, pre-ready shots, and duplicate shots."""
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            import java.util.*;
            var g = GameEngine.createGame();
            String id = String.valueOf(g.get("id"));

            boolean caught = false;
            try { GameEngine.fireShot(id, 0, 0); } catch (Exception e) { caught = true; }
            if (!caught) throw new RuntimeException("pre-ready shot not rejected");

            var overlap = List.of(
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 0, "col", 0, "length", 4, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal")
            );
            caught = false;
            try { GameEngine.placeShips(id, "p1", overlap); } catch (Exception e) { caught = true; }
            if (!caught) throw new RuntimeException("overlap not rejected");

            var g2 = GameEngine.createGame();
            String id2 = String.valueOf(g2.get("id"));
            var p1 = List.of(
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 2, "col", 0, "length", 4, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal")
            );
            var p2 = List.of(
                Map.of("row", 0, "col", 6, "length", 5, "orientation", "vertical"),
                Map.of("row", 1, "col", 8, "length", 4, "orientation", "vertical"),
                Map.of("row", 6, "col", 6, "length", 3, "orientation", "vertical"),
                Map.of("row", 6, "col", 8, "length", 3, "orientation", "vertical"),
                Map.of("row", 8, "col", 1, "length", 2, "orientation", "horizontal")
            );
            GameEngine.placeShips(id2, "p1", p1);
            GameEngine.placeShips(id2, "p2", p2);
            GameEngine.fireShot(id2, 0, 0);
            GameEngine.fireShot(id2, 9, 9);
            caught = false;
            try { GameEngine.fireShot(id2, 0, 0); } catch (Exception e) { caught = true; }
            if (!caught) throw new RuntimeException("duplicate shot not rejected");
            System.out.print("OK");
            """
        )
        assert proc.returncode == 0, f"Invalid placements test failed: {proc.stderr!r} {proc.stdout!r}"

    def test_engine_rejects_wrong_fleet_length_multiset(self, server) -> None:
        """Engine rejects fleets whose ship lengths are not exactly 5, 4, 3, 3, 2."""
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            import java.util.*;
            var g = GameEngine.createGame();
            String id = String.valueOf(g.get("id"));
            var badFleet = List.of(
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 2, "col", 0, "length", 4, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 4, "orientation", "horizontal")
            );
            boolean caught = false;
            try { GameEngine.placeShips(id, "p1", badFleet); } catch (Exception e) { caught = true; }
            if (!caught) throw new RuntimeException("Bad fleet lengths accepted");
            System.out.print("OK");
            """
        )
        assert proc.returncode == 0, f"Fleet length multiset enforcement failed: {proc.stderr!r} {proc.stdout!r}"

    def test_engine_accepts_reordered_fleet_entries(self, server) -> None:
        """Engine accepts the same valid placements when the five ships are listed in a different order."""
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            import java.util.*;
            var g = GameEngine.createGame();
            String id = String.valueOf(g.get("id"));
            var reordered = List.of(
                Map.of("row", 2, "col", 0, "length", 4, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal")
            );
            try {
                GameEngine.placeShips(id, "p1", reordered);
                System.out.print("OK");
            } catch (Exception e) {
                throw new RuntimeException("Reordered fleet should be accepted: " + e.getMessage());
            }
            """
        )
        assert proc.returncode == 0, f"Reordered fleet should be accepted: {proc.stderr!r} {proc.stdout!r}"

    def test_engine_10x10_bounds(self, server) -> None:
        """Engine accepts 0..9 and rejects row/col 10."""
        proc = run_jshell(
            """
            import com.battleship.GameEngine;
            import java.util.*;
            var g = GameEngine.createGame();
            String id = String.valueOf(g.get("id"));
            var p1 = List.of(
                Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                Map.of("row", 2, "col", 0, "length", 4, "orientation", "horizontal"),
                Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal")
            );
            var altP2 = List.of(
                Map.of("row", 0, "col", 5, "length", 5, "orientation", "vertical"),
                Map.of("row", 1, "col", 7, "length", 4, "orientation", "vertical"),
                Map.of("row", 6, "col", 5, "length", 3, "orientation", "vertical"),
                Map.of("row", 6, "col", 7, "length", 3, "orientation", "vertical"),
                Map.of("row", 9, "col", 0, "length", 2, "orientation", "horizontal")
            );
            GameEngine.placeShips(id, "p1", p1);
            GameEngine.placeShips(id, "p2", altP2);
            GameEngine.fireShot(id, 0, 9);
            boolean caught = false;
            try { GameEngine.fireShot(id, 10, 0); } catch (Exception e) { caught = true; }
            if (!caught) throw new RuntimeException("row 10 should be rejected");
            System.out.print("OK");
            """
        )
        assert proc.returncode == 0, f"10x10 bounds test failed: {proc.stderr!r} {proc.stdout!r}"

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

    def test_npm_dependencies_pinned(self) -> None:
        """npm dependencies use exact versions (no ^ or ~)."""
        import json as _json

        pkg = Path("/app/package.json")
        if pkg.exists():
            data = _json.loads(pkg.read_text())
            deps = data.get("dependencies", {})
            for name, ver in deps.items():
                assert "~" not in str(ver) and "^" not in str(ver), (
                    f"npm dependency {name} must be pinned (no ^ or ~): got {ver}"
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
        """Server binds to 0.0.0.0."""
        found = False
        for java_dir in [Path("/app/src/main/java"), Path("/app/src")]:
            if not java_dir.is_dir():
                continue
            for path in java_dir.rglob("*.java"):
                content = path.read_text(encoding="utf-8", errors="ignore")
                if "0.0.0.0" in content:
                    found = True
                    break
            if found:
                break
        if not found and SERVER_FILE.exists():
            content = SERVER_FILE.read_text(encoding="utf-8", errors="ignore")
            if "0.0.0.0" in content:
                found = True
        assert found, "Server must bind to 0.0.0.0"

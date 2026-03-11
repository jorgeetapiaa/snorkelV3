"""Tests for milestone 3. Run this file alone to verify only milestone 3."""

import os
import sqlite3
import subprocess
import time

import httpx


P1_SHIPS = [
    {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
    {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
    {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
    {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
    {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
]

P2_SHIPS = [
    {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
    {"row": 0, "col": 8, "length": 4, "orientation": "vertical"},
    {"row": 5, "col": 8, "length": 3, "orientation": "vertical"},
    {"row": 7, "col": 0, "length": 3, "orientation": "horizontal"},
    {"row": 9, "col": 5, "length": 2, "orientation": "horizontal"},
]


class TestMilestone3:
    """Milestone 3: full interactive REST API behavior."""

    _server_proc = None
    _base = "http://localhost:3000"

    @classmethod
    def _start_server(cls) -> None:
        if cls._server_proc is not None:
            return
        env = {"PORT": "3000", **os.environ}
        cls._server_proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        for _ in range(40):
            try:
                r = httpx.get(f"{cls._base}/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except Exception:
                pass
            time.sleep(0.2)
        cls._stop_server()
        raise RuntimeError("Server did not become healthy on port 3000")

    @classmethod
    def _stop_server(cls) -> None:
        if cls._server_proc is None:
            return
        try:
            cls._server_proc.terminate()
            cls._server_proc.wait(timeout=2)
        except Exception:
            pass
        cls._server_proc = None

    @staticmethod
    def _start_server_on_port(port: int) -> subprocess.Popen:
        env = {"PORT": str(port), **os.environ}
        proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        base = f"http://localhost:{port}"
        for _ in range(40):
            try:
                r = httpx.get(f"{base}/health", timeout=1.0)
                if r.status_code == 200:
                    return proc
            except Exception:
                pass
            time.sleep(0.2)
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            pass
        raise RuntimeError(f"Server did not become healthy on port {port}")

    def _register_pair(self) -> tuple[str, str]:
        r1 = httpx.post(f"{self._base}/register", json={"name": "A"}, timeout=5.0)
        r2 = httpx.post(f"{self._base}/register", json={"name": "B"}, timeout=5.0)
        assert r1.status_code in (200, 201) and r2.status_code in (200, 201)
        return r1.json()["playerId"], r2.json()["playerId"]

    def _create_active_game(self) -> tuple[str, str, str]:
        p1, p2 = self._register_pair()
        cr = httpx.post(f"{self._base}/games", json={"playerId": p1}, timeout=5.0)
        assert cr.status_code in (200, 201), f"Create game failed: {cr.status_code} {cr.text}"
        game_id = cr.json()["gameId"]
        jr = httpx.post(
            f"{self._base}/games/{game_id}/join",
            json={"playerId": p2},
            timeout=5.0,
        )
        assert jr.status_code == 200, f"Join failed: {jr.status_code} {jr.text}"
        return game_id, p1, p2

    def test_health_is_json_and_ok(self) -> None:
        """GET /health returns 200 JSON with status indicating ok."""
        self._start_server()
        r = httpx.get(f"{self._base}/health", timeout=2.0)
        assert r.status_code == 200
        assert "application/json" in r.headers.get("content-type", "").lower()
        data = r.json()
        assert data.get("status") == "ok" or "ok" in str(data).lower()

    def test_db_initialized_on_startup(self) -> None:
        """DB exists with required tables before first API request."""
        port = 3110
        proc = None
        try:
            proc = self._start_server_on_port(port)
            deadline = time.time() + 6
            required = {"players", "games", "shots", "scores"}
            while time.time() < deadline:
                if os.path.exists("/app/data/games.db"):
                    conn = sqlite3.connect("/app/data/games.db")
                    try:
                        cur = conn.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        )
                        tables = {r[0] for r in cur.fetchall()}
                        if required.issubset(tables):
                            return
                    finally:
                        conn.close()
                time.sleep(0.2)
            raise AssertionError("Expected DB file and schema on startup")
        finally:
            if proc is not None:
                try:
                    proc.terminate()
                    proc.wait(timeout=2)
                except Exception:
                    pass

    def test_register_create_join_and_get_game(self) -> None:
        """Register players, create game, join game, and retrieve game state."""
        self._start_server()
        p1, p2 = self._register_pair()
        cr = httpx.post(f"{self._base}/games", json={"playerId": p1}, timeout=5.0)
        assert cr.status_code in (200, 201)
        created = cr.json()
        assert created.get("status") == "waiting"
        game_id = created["gameId"]
        jr = httpx.post(
            f"{self._base}/games/{game_id}/join", json={"playerId": p2}, timeout=5.0
        )
        assert jr.status_code == 200
        assert jr.json().get("status") == "active"
        gr = httpx.get(f"{self._base}/games/{game_id}", timeout=5.0)
        assert gr.status_code == 200
        data = gr.json()
        assert data.get("gameId") == game_id
        assert data.get("status") in {"waiting", "active", "finished"}
        assert data.get("player1Id") == p1
        assert data.get("player2Id") == p2

    def test_join_full_game_returns_400_or_404(self) -> None:
        """Joining a full game must return 400 or 404."""
        self._start_server()
        game_id, p1, p2 = self._create_active_game()
        extra = httpx.post(f"{self._base}/register", json={"name": "C"}, timeout=5.0)
        p3 = extra.json()["playerId"]
        full = httpx.post(
            f"{self._base}/games/{game_id}/join", json={"playerId": p3}, timeout=5.0
        )
        assert full.status_code in (400, 404), (
            f"Expected 400/404 when joining full game, got {full.status_code}"
        )
        assert p1 != p2

    def test_place_rejects_invalid_overlap(self) -> None:
        """Placement endpoint rejects overlapping ships with 400."""
        self._start_server()
        game_id, p1, _ = self._create_active_game()
        bad = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        r = httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p1, "ships": bad},
            timeout=5.0,
        )
        assert r.status_code == 400

    def test_shot_before_both_players_place_returns_400(self) -> None:
        """Shots before both players place ships must return 400."""
        self._start_server()
        game_id, p1, _ = self._create_active_game()
        only_one = httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p1, "ships": P1_SHIPS},
            timeout=5.0,
        )
        assert only_one.status_code == 200
        shot = httpx.post(
            f"{self._base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert shot.status_code == 400

    def test_turn_enforcement_and_shot_contract(self) -> None:
        """Shots enforce turn order and return required result/gameOver/winner keys."""
        self._start_server()
        game_id, p1, p2 = self._create_active_game()
        r1 = httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p1, "ships": P1_SHIPS},
            timeout=5.0,
        )
        r2 = httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p2, "ships": P2_SHIPS},
            timeout=5.0,
        )
        assert r1.status_code == 200 and r2.status_code == 200

        wrong_turn = httpx.post(
            f"{self._base}/games/{game_id}/shots",
            json={"playerId": p2, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert wrong_turn.status_code == 400

        ok_shot = httpx.post(
            f"{self._base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 6},
            timeout=5.0,
        )
        assert ok_shot.status_code == 200, ok_shot.text
        data = ok_shot.json()
        assert data.get("result") in {"hit", "miss", "sink"}
        assert "gameOver" in data and "winner" in data
        assert isinstance(data["gameOver"], bool)
        if data["gameOver"] is False:
            assert data["winner"] is None

    def test_scores_update_after_game_finishes(self) -> None:
        """When game finishes, winner gains win and both players gain totalGames."""
        self._start_server()
        game_id, p1, p2 = self._create_active_game()
        httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p1, "ships": P1_SHIPS},
            timeout=5.0,
        )
        httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p2, "ships": P2_SHIPS},
            timeout=5.0,
        )

        p2_cells = set()
        for ship in P2_SHIPS:
            for i in range(ship["length"]):
                if ship["orientation"] == "horizontal":
                    p2_cells.add((ship["row"], ship["col"] + i))
                else:
                    p2_cells.add((ship["row"] + i, ship["col"]))

        won = False
        filler_row = 9
        filler_col = 9
        for row, col in sorted(p2_cells):
            shot = httpx.post(
                f"{self._base}/games/{game_id}/shots",
                json={"playerId": p1, "row": row, "col": col},
                timeout=5.0,
            )
            assert shot.status_code == 200, shot.text
            payload = shot.json()
            if payload.get("gameOver"):
                won = True
                break
            reply = httpx.post(
                f"{self._base}/games/{game_id}/shots",
                json={"playerId": p2, "row": filler_row, "col": filler_col},
                timeout=5.0,
            )
            assert reply.status_code == 200, reply.text
            filler_col -= 1
            if filler_col < 0:
                filler_col = 9
                filler_row -= 1
            if filler_row < 0:
                filler_row = 9

        assert won, "Expected gameOver true after sinking all player2 ship cells"
        scores = httpx.get(f"{self._base}/scores", timeout=5.0)
        assert scores.status_code == 200
        body = scores.json()
        assert "scores" in body and isinstance(body["scores"], list)
        by_id = {row["playerId"]: row for row in body["scores"] if "playerId" in row}
        assert p1 in by_id and p2 in by_id
        assert by_id[p1]["wins"] >= 1
        assert by_id[p1]["totalGames"] >= 1
        assert by_id[p2]["totalGames"] >= 1

    def test_persistence_after_flow(self) -> None:
        """Players, game rows, and shot history are persisted in SQLite."""
        self._start_server()
        game_id, p1, p2 = self._create_active_game()
        httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p1, "ships": P1_SHIPS},
            timeout=5.0,
        )
        httpx.post(
            f"{self._base}/games/{game_id}/place",
            json={"playerId": p2, "ships": P2_SHIPS},
            timeout=5.0,
        )
        httpx.post(
            f"{self._base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 6},
            timeout=5.0,
        )

        conn = sqlite3.connect("/app/data/games.db")
        try:
            pcount = conn.execute(
                "SELECT COUNT(*) FROM players WHERE id IN (?, ?)", (p1, p2)
            ).fetchone()[0]
            assert pcount == 2
            game = conn.execute(
                "SELECT id, status FROM games WHERE id = ?", (game_id,)
            ).fetchone()
            assert game is not None
            scount = conn.execute(
                "SELECT COUNT(*) FROM shots WHERE game_id = ?", (game_id,)
            ).fetchone()[0]
            assert scount >= 1
        finally:
            conn.close()

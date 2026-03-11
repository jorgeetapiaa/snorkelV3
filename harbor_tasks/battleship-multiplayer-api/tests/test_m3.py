"""Tests for milestone 3. Run this file alone to verify only milestone 3: pytest tests/test_m3.py"""

import os
import sqlite3
import subprocess
import time

import httpx


class TestMilestone3:
    """Tests for milestone 3: Integrate game API (register, join game, submit shots, score updates)."""

    _server_proc = None

    @classmethod
    def _start_server(cls) -> None:
        """Start the Express server in the background; wait until it responds."""
        if cls._server_proc is not None:
            return
        port = 3000
        env = {"PORT": str(port), **__import__("os").environ}
        cls._server_proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        base = f"http://localhost:{port}"
        for _ in range(30):
            try:
                r = httpx.get(f"{base}/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except Exception:
                pass
            time.sleep(0.2)
        try:
            cls._server_proc.terminate()
            cls._server_proc.wait(timeout=2)
        except Exception:
            pass
        raise RuntimeError("Server did not become ready within timeout")

    @staticmethod
    def _start_server_on_port(port: int) -> subprocess.Popen:
        """Start server on a specific port and wait for /health readiness."""
        env = {"PORT": str(port), **os.environ}
        proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        base = f"http://localhost:{port}"
        for _ in range(30):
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
        raise RuntimeError(f"Server did not become ready on port {port}")

    @staticmethod
    def _stop_server_proc(proc: subprocess.Popen | None) -> None:
        """Terminate a server process safely."""
        if proc is None:
            return
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            pass

    @staticmethod
    def _wait_for_db_initialized_without_http(timeout_sec: float = 6.0) -> None:
        """
        Verify DB file + required tables appear after startup without making HTTP calls.
        This guards against lazy DB creation on first API request.
        """
        deadline = time.time() + timeout_sec
        db_path = "/app/data/games.db"
        required = {"players", "games", "shots", "scores"}
        while time.time() < deadline:
            if os.path.exists(db_path):
                try:
                    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
                    try:
                        cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
                        tables = {row[0] for row in cur.fetchall()}
                    finally:
                        conn.close()
                    if required.issubset(tables):
                        return
                except sqlite3.Error:
                    # DB may still be initializing; keep polling.
                    pass
            time.sleep(0.2)
        raise AssertionError(
            "DB must be initialized on server startup before any API request "
            "(expected /app/data/games.db with players/games/shots/scores tables)"
        )

    @staticmethod
    def _p2_filler_shots() -> list[tuple[int, int]]:
        """Deterministic unique miss cells for alternating turns in endgame loops."""
        return [(row, col) for row in range(9, -1, -1) for col in range(9, 4, -1)]

    def test_server_uses_port_env_or_3000(self) -> None:
        """Server listens on process.env.PORT || 3000 (fallback when PORT unset)."""
        if self._server_proc is not None:
            return
        env = {k: v for k, v in os.environ.items() if k != "PORT"}
        self._server_proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        base = "http://localhost:3000"
        for _ in range(30):
            try:
                r = httpx.get(f"{base}/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except Exception:
                pass
            time.sleep(0.2)
        try:
            self._server_proc.terminate()
            self._server_proc.wait(timeout=2)
        except Exception:
            pass
        raise RuntimeError("Server did not become ready on port 3000 when PORT unset")

    def test_server_starts(self) -> None:
        """Server starts and GET /health returns 200 with status ok (required for readiness)."""
        self._start_server()
        r = httpx.get("http://localhost:3000/health", timeout=2.0)
        assert r.status_code == 200, f"GET /health must return 200, got {r.status_code}"
        data = r.json()
        assert data.get("status") == "ok" or "ok" in str(data).lower(), (
            f"GET /health body must indicate ok (e.g. status: ok): {data}"
        )

    def test_api_responses_are_json(self) -> None:
        """All API responses must be JSON (Content-Type: application/json) for every endpoint."""
        self._start_server()
        base = "http://localhost:3000"

        def assert_json_content_type(r: httpx.Response, endpoint: str) -> None:
            ct = r.headers.get("content-type", "").lower()
            assert "application/json" in ct, (
                f"{endpoint} must return JSON. Content-Type: {r.headers.get('content-type')}"
            )

        # GET /health
        r = httpx.get(f"{base}/health", timeout=2.0)
        assert r.status_code == 200
        assert_json_content_type(r, "GET /health")

        # POST /register
        r = httpx.post(f"{base}/register", json={"name": "JsonTest"}, timeout=5.0)
        assert r.status_code in (200, 201)
        assert_json_content_type(r, "POST /register")
        p1 = r.json()["playerId"]

        r2 = httpx.post(f"{base}/register", json={"name": "JsonTest2"}, timeout=5.0)
        assert r2.status_code in (200, 201)
        assert_json_content_type(r2, "POST /register")
        p2 = r2.json()["playerId"]

        # POST /games
        r = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=5.0)
        assert r.status_code in (200, 201)
        assert_json_content_type(r, "POST /games")
        game_id = r.json()["gameId"]

        # POST /games/:id/join
        r = httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        assert r.status_code == 200
        assert_json_content_type(r, "POST /games/:id/join")

        # POST /games/:id/place
        ships = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        for pid, label in [(p1, "P1"), (p2, "P2")]:
            r = httpx.post(f"{base}/games/{game_id}/place", json={"playerId": pid, "ships": ships}, timeout=5.0)
            assert r.status_code == 200, f"Place {label} failed: {r.status_code}"
            assert_json_content_type(r, f"POST /games/:id/place ({label})")

        # POST /games/:id/shots
        r = httpx.post(f"{base}/games/{game_id}/shots", json={"playerId": p1, "row": 0, "col": 0}, timeout=5.0)
        assert r.status_code == 200
        assert_json_content_type(r, "POST /games/:id/shots")

        # GET /games/:id
        r = httpx.get(f"{base}/games/{game_id}", timeout=5.0)
        assert r.status_code == 200
        assert_json_content_type(r, "GET /games/:id")

        # GET /scores
        r = httpx.get(f"{base}/scores", timeout=5.0)
        assert r.status_code == 200
        assert_json_content_type(r, "GET /scores")

        # Error responses (4xx) must also be JSON
        r = httpx.get(f"{base}/games/nonexistent-game-id-12345", timeout=5.0)
        assert r.status_code == 404
        assert_json_content_type(r, "GET /games/:id (404)")
        r = httpx.post(
            f"{base}/games/nonexistent-game-id-12345/join",
            json={"playerId": p1},
            timeout=5.0,
        )
        assert r.status_code == 404
        assert_json_content_type(r, "POST /games/:id/join (404)")

    def test_register_returns_player_id(self) -> None:
        """POST /register with name returns 201 and body contains playerId and name."""
        self._start_server()
        r = httpx.post(
            "http://localhost:3000/register",
            json={"name": "TestPlayer"},
            timeout=5.0,
        )
        assert r.status_code in (200, 201), f"Expected 200/201, got {r.status_code}: {r.text}"
        data = r.json()
        assert "playerId" in data, f"Response must contain playerId: {data}"
        assert data.get("name") == "TestPlayer", f"Response name should be TestPlayer: {data}"

    def test_create_game_and_join(self) -> None:
        """POST /games creates a game; POST /games/:id/join allows second player to join."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "P1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "P2"}, timeout=5.0)
        assert r1.status_code in (200, 201) and r2.status_code in (200, 201)
        p1 = r1.json()["playerId"]
        p2 = r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        assert cr.status_code in (200, 201), f"Create game failed: {cr.status_code} {cr.text}"
        game_data = cr.json()
        assert "gameId" in game_data, f"Create game response must contain gameId: {game_data}"
        assert "playerId" in game_data, f"Create game response must contain playerId: {game_data}"
        assert game_data.get("status") == "waiting", (
            f"Create game response must have status 'waiting': {game_data}"
        )
        game_id = game_data["gameId"]
        jr = httpx.post(
            f"http://localhost:3000/games/{game_id}/join",
            json={"playerId": p2},
            timeout=5.0,
        )
        assert jr.status_code == 200, f"Join game failed: {jr.status_code} {jr.text}"
        join_data = jr.json()
        assert join_data.get("status") == "active", (
            f"Join response must set status 'active': {join_data}"
        )

    def test_db_initialized_before_any_api_request(self) -> None:
        """DB file and required tables exist on startup, before the first HTTP API call."""
        port = 3102
        proc = None
        try:
            env = {"PORT": str(port), **os.environ}
            proc = subprocess.Popen(
                ["node", "server.js"],
                cwd="/app",
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            self._wait_for_db_initialized_without_http(timeout_sec=6.0)
        finally:
            self._stop_server_proc(proc)

    def test_creator_is_player1(self) -> None:
        """Game creator is player 1; GET /games/:id returns player1Id equal to creator."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "Creator"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "Other"}, timeout=5.0)
        creator_id = r1.json()["playerId"]
        other_id = r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": creator_id}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": other_id}, timeout=5.0)
        r = httpx.get(f"http://localhost:3000/games/{game_id}", timeout=5.0)
        assert r.status_code == 200, f"GET game failed: {r.status_code} {r.text}"
        data = r.json()
        assert data.get("player1Id") == creator_id, (
            f"Creator must be player 1: player1Id={data.get('player1Id')} creator={creator_id}"
        )

    def test_join_full_game_returns_404_or_400(self) -> None:
        """POST /games/:id/join returns 404 or 400 when game already has two players (full)."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "J1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "J2"}, timeout=5.0)
        r3 = httpx.post("http://localhost:3000/register", json={"name": "J3"}, timeout=5.0)
        p1, p2, p3 = r1.json()["playerId"], r2.json()["playerId"], r3.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        j2 = httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        assert j2.status_code == 200, f"Second player join must succeed: {j2.status_code}"
        j3 = httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p3}, timeout=5.0)
        assert j3.status_code in (400, 404), (
            f"Join when game is full must return 400 or 404, got {j3.status_code}: {j3.text}"
        )

    def test_shots_before_both_place_return_400(self) -> None:
        """POST /games/:id/shots returns 400 when both players have not yet placed ships."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "T1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "T2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        # P2 has not placed; P1 tries to fire
        shot = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert shot.status_code == 400, (
            f"Shot before both players place must return 400, got {shot.status_code}: {shot.text}"
        )

    def test_place_ships_and_fire_shot(self) -> None:
        """POST /games/:id/place accepts ship placements; POST /games/:id/shots returns hit|miss|sink."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "A"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "B"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        pl1 = httpx.post(
            f"http://localhost:3000/games/{game_id}/place",
            json={"playerId": p1, "ships": ships1},
            timeout=5.0,
        )
        pl2 = httpx.post(
            f"http://localhost:3000/games/{game_id}/place",
            json={"playerId": p2, "ships": ships2},
            timeout=5.0,
        )
        assert pl1.status_code == 200 and pl2.status_code == 200, (
            f"Place failed: p1={pl1.status_code} p2={pl2.status_code}"
        )
        shot = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert shot.status_code == 200, f"Shot failed: {shot.status_code} {shot.text}"
        data = shot.json()
        assert data.get("result") in ("hit", "miss", "sink"), f"Shot result must be hit|miss|sink: {data}"

    def test_scores_endpoint_returns_list(self) -> None:
        """GET /scores returns 200 with scores array; each item has playerId, name, wins, totalGames."""
        self._start_server()
        r = httpx.get("http://localhost:3000/scores", timeout=5.0)
        assert r.status_code == 200, f"GET /scores failed: {r.status_code} {r.text}"
        data = r.json()
        assert "scores" in data, f"Response must contain 'scores' key: {data}"
        assert isinstance(data["scores"], list), "scores must be an array"
        for item in data["scores"]:
            assert "name" in item, f"Each score item must include name (instruction: playerId, name, wins, totalGames): {item}"

    def test_place_rejects_overlap(self) -> None:
        """POST /games/:id/place returns 400 when ships overlap."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "X"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "Y"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        # Two ships overlapping: both cover (0,0) and (0,1)
        overlapping = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        pl = httpx.post(
            f"http://localhost:3000/games/{game_id}/place",
            json={"playerId": p1, "ships": overlapping},
            timeout=5.0,
        )
        assert pl.status_code == 400, (
            f"Place with overlapping ships must return 400, got {pl.status_code}: {pl.text}"
        )

    def test_place_rejects_adjacent(self) -> None:
        """POST /games/:id/place returns 400 when ships are adjacent (including diagonally)."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "A1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "B1"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        # Correct fleet [5,4,3,3,2]. Ship (0,0)-(0,4) and (1,0)-(4,0) touch vertically.
        # Ship (0,6)-(0,8) and (1,6)-(3,6) touch vertically. 400 must be for adjacency.
        adjacent = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 1, "col": 0, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 6, "length": 3, "orientation": "horizontal"},
            {"row": 1, "col": 6, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 2, "orientation": "horizontal"},
        ]
        pl = httpx.post(
            f"http://localhost:3000/games/{game_id}/place",
            json={"playerId": p1, "ships": adjacent},
            timeout=5.0,
        )
        assert pl.status_code == 400, (
            f"Place with adjacent ships must return 400, got {pl.status_code}: {pl.text}"
        )

    def test_place_rejects_diagonal_adjacent(self) -> None:
        """POST /games/:id/place returns 400 when ships are diagonally adjacent (no touch)."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "D1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "D2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        # Ship (0,0)-(0,4) and ship (1,5)-(1,8): (0,4) and (1,5) are diagonally adjacent
        diagonal_adjacent = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 1, "col": 5, "length": 4, "orientation": "horizontal"},
            {"row": 3, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 5, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 7, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        pl = httpx.post(
            f"http://localhost:3000/games/{game_id}/place",
            json={"playerId": p1, "ships": diagonal_adjacent},
            timeout=5.0,
        )
        assert pl.status_code == 400, (
            f"Place with diagonally adjacent ships must return 400, got {pl.status_code}: {pl.text}"
        )

    def test_place_rejects_invalid_fleet_or_bounds(self) -> None:
        """POST /games/:id/place returns 400 for wrong fleet (lengths/count) or out-of-bounds."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "F1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "F2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        # Wrong fleet: only 4 ships (must be 5 with lengths 5,4,3,3,2)
        wrong_count = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
        ]
        pl = httpx.post(
            f"http://localhost:3000/games/{game_id}/place",
            json={"playerId": p1, "ships": wrong_count},
            timeout=5.0,
        )
        assert pl.status_code == 400, (
            f"Place with wrong ship count must return 400, got {pl.status_code}: {pl.text}"
        )
        # Out of bounds: ship at (9,0) length 2 vertical extends to row 10 (board is 0-9)
        out_of_bounds = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 9, "col": 0, "length": 2, "orientation": "vertical"},
        ]
        pl2 = httpx.post(
            f"http://localhost:3000/games/{game_id}/place",
            json={"playerId": p1, "ships": out_of_bounds},
            timeout=5.0,
        )
        assert pl2.status_code == 400, (
            f"Place with out-of-bounds ship must return 400, got {pl2.status_code}: {pl2.text}"
        )

    def test_wrong_turn_returns_400(self) -> None:
        """POST /games/:id/shots returns 400 when it is not that player's turn."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "P1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "P2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p2, "ships": ships2}, timeout=5.0)
        # P1's turn first; P2 firing should get 400
        shot = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p2, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert shot.status_code == 400, (
            f"Shot out of turn must return 400, got {shot.status_code}: {shot.text}"
        )

    def test_duplicate_shot_returns_400_and_turn_does_not_advance(self) -> None:
        """Duplicate shots are rejected with 400 and do not advance turn."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "Dup1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "Dup2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p2, "ships": ships2}, timeout=5.0)

        p1_shot = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 6},
            timeout=5.0,
        )
        assert p1_shot.status_code == 200, f"Initial P1 shot failed: {p1_shot.status_code} {p1_shot.text}"

        p2_first = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 9},
            timeout=5.0,
        )
        assert p2_first.status_code == 200, f"Initial P2 shot failed: {p2_first.status_code} {p2_first.text}"

        p1_second = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p1, "row": 1, "col": 6},
            timeout=5.0,
        )
        assert p1_second.status_code == 200, f"Second P1 shot failed: {p1_second.status_code} {p1_second.text}"

        duplicate = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 9},
            timeout=5.0,
        )
        assert duplicate.status_code == 400, (
            f"Duplicate shot must return 400, got {duplicate.status_code}: {duplicate.text}"
        )

        still_p2_turn = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 8},
            timeout=5.0,
        )
        assert still_p2_turn.status_code == 200, (
            "Turn should not advance on duplicate-shot rejection; "
            f"P2 retry should succeed, got {still_p2_turn.status_code}: {still_p2_turn.text}"
        )

    def test_404_shot_invalid_player(self) -> None:
        """POST /games/:id/shots returns 404 when playerId is not in the game."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "Q1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "Q2"}, timeout=5.0)
        r3 = httpx.post("http://localhost:3000/register", json={"name": "Q3"}, timeout=5.0)
        p1, p2, p3 = r1.json()["playerId"], r2.json()["playerId"], r3.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p2, "ships": ships2}, timeout=5.0)
        shot = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p3, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert shot.status_code == 404, (
            f"Shot with player not in game must return 404, got {shot.status_code}: {shot.text}"
        )

    def test_404_nonexistent_game(self) -> None:
        """GET /games/:id and POST /games/:id/join return 404 for nonexistent game id."""
        self._start_server()
        r = httpx.get("http://localhost:3000/games/nonexistent-game-id-12345", timeout=5.0)
        assert r.status_code == 404, f"GET nonexistent game must return 404, got {r.status_code}"
        r1 = httpx.post("http://localhost:3000/register", json={"name": "J"}, timeout=5.0)
        p = r1.json()["playerId"]
        jr = httpx.post(
            "http://localhost:3000/games/nonexistent-game-id-12345/join",
            json={"playerId": p},
            timeout=5.0,
        )
        assert jr.status_code == 404, f"JOIN nonexistent game must return 404, got {jr.status_code}"

    def test_404_shots_nonexistent_game(self) -> None:
        """POST /games/:id/shots returns 404 when game does not exist."""
        self._start_server()
        r = httpx.post("http://localhost:3000/register", json={"name": "Shot404"}, timeout=5.0)
        p = r.json()["playerId"]
        shot = httpx.post(
            "http://localhost:3000/games/nonexistent-game-id-99999/shots",
            json={"playerId": p, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert shot.status_code == 404, (
            f"Shots on nonexistent game must return 404, got {shot.status_code}: {shot.text}"
        )

    def test_shot_response_has_game_over_winner(self) -> None:
        """POST /games/:id/shots response includes gameOver and winner keys."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "S1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "S2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p2, "ships": ships2}, timeout=5.0)
        shot = httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 0},
            timeout=5.0,
        )
        assert shot.status_code == 200, f"Shot failed: {shot.status_code} {shot.text}"
        data = shot.json()
        assert "gameOver" in data, f"Shot response must include gameOver: {data}"
        assert "winner" in data, f"Shot response must include winner: {data}"
        assert data.get("gameOver") is False, (
            f"First successful shot in a fresh game should not end game: {data}"
        )
        assert data.get("winner") is None, (
            f"winner must be null when gameOver is false: {data}"
        )

    def test_db_initialization_is_idempotent_on_startup(self) -> None:
        """Restarting the server preserves existing DB data and still becomes healthy."""
        port = 3101
        base = f"http://localhost:{port}"
        proc1 = None
        proc2 = None
        try:
            proc1 = self._start_server_on_port(port)
            reg = httpx.post(f"{base}/register", json={"name": "IdemInitPlayer"}, timeout=5.0)
            assert reg.status_code in (200, 201), (
                f"Initial register on first startup failed: {reg.status_code} {reg.text}"
            )
            player_id = reg.json().get("playerId")
            assert player_id, f"Register response must include playerId: {reg.text}"

            self._stop_server_proc(proc1)
            proc1 = None

            # Starting again should not fail and must not wipe existing DB data.
            proc2 = self._start_server_on_port(port)
            conn = sqlite3.connect("/app/data/games.db")
            try:
                cur = conn.execute("SELECT COUNT(*) FROM players WHERE id = ?", (player_id,))
                count = cur.fetchone()[0]
                assert count == 1, (
                    "DB initialization should be idempotent on startup and preserve existing rows"
                )
            finally:
                conn.close()
        finally:
            self._stop_server_proc(proc1)
            self._stop_server_proc(proc2)

    def test_game_status_finished_after_game_over(self) -> None:
        """After gameOver true, GET /games/:id status is exactly 'finished'."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "FStatus1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "FStatus2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p2, "ships": ships2}, timeout=5.0)

        p2_cells = [
            (0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (6, 6), (7, 6), (8, 6), (9, 6),
            (0, 8), (1, 8), (2, 8), (4, 8), (5, 8), (6, 8), (8, 8), (9, 8),
        ]
        filler_shots = self._p2_filler_shots()
        filler_index = 0
        saw_game_over = False
        for row, col in p2_cells:
            shot = httpx.post(
                f"http://localhost:3000/games/{game_id}/shots",
                json={"playerId": p1, "row": row, "col": col},
                timeout=5.0,
            )
            assert shot.status_code == 200, f"Shot ({row},{col}) failed: {shot.status_code} {shot.text}"
            if shot.json().get("gameOver") is True:
                saw_game_over = True
                break
            # Let P2 take a legal turn between P1 shots.
            reply = httpx.post(
                f"http://localhost:3000/games/{game_id}/shots",
                json={
                    "playerId": p2,
                    "row": filler_shots[filler_index][0],
                    "col": filler_shots[filler_index][1],
                },
                timeout=5.0,
            )
            assert reply.status_code == 200, (
                f"Expected legal alternating shot for P2, got {reply.status_code}: {reply.text}"
            )
            filler_index += 1

        assert saw_game_over, "Expected to reach gameOver true after sinking all P2 ship cells"
        game_r = httpx.get(f"http://localhost:3000/games/{game_id}", timeout=5.0)
        assert game_r.status_code == 200, f"GET /games/:id failed: {game_r.status_code} {game_r.text}"
        assert game_r.json().get("status") == "finished", (
            f"Finished game must report status 'finished': {game_r.json()}"
        )

    def test_get_game_has_required_fields(self) -> None:
        """GET /games/:id returns 200 with gameId, status, player1Id, player2Id."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "G1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "G2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        r = httpx.get(f"http://localhost:3000/games/{game_id}", timeout=5.0)
        assert r.status_code == 200, f"GET game failed: {r.status_code} {r.text}"
        data = r.json()
        for key in ("gameId", "status", "player1Id", "player2Id"):
            assert key in data, f"GET /games/:id must include {key}: {data}"

    def test_scores_updated_after_game_finish(self) -> None:
        """When a game ends, GET /scores reflects winner wins and both players' totalGames."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "W1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "W2"}, timeout=5.0)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p2, "ships": ships2}, timeout=5.0)
        # P1 fires at P2's ships until all sunk (P2 ships at col 6 and 8)
        p2_cells = [
            (0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (6, 6), (7, 6), (8, 6), (9, 6),
            (0, 8), (1, 8), (2, 8), (4, 8), (5, 8), (6, 8), (8, 8), (9, 8),
        ]
        filler_shots = self._p2_filler_shots()
        filler_index = 0
        for row, col in p2_cells:
            shot = httpx.post(
                f"http://localhost:3000/games/{game_id}/shots",
                json={"playerId": p1, "row": row, "col": col},
                timeout=5.0,
            )
            assert shot.status_code == 200, f"Shot ({row},{col}) failed: {shot.status_code} {shot.text}"
            if shot.json().get("gameOver"):
                break
            shot = httpx.post(
                f"http://localhost:3000/games/{game_id}/shots",
                json={
                    "playerId": p2,
                    "row": filler_shots[filler_index][0],
                    "col": filler_shots[filler_index][1],
                },
                timeout=5.0,
            )
            assert shot.status_code == 200, (
                f"Expected legal alternating shot for P2, got {shot.status_code}: {shot.text}"
            )
            filler_index += 1
        scores_r = httpx.get("http://localhost:3000/scores", timeout=5.0)
        assert scores_r.status_code == 200, f"GET /scores failed: {scores_r.status_code}"
        scores_data = scores_r.json()
        scores_list = scores_data.get("scores", [])
        by_id = {s["playerId"]: s for s in scores_list if "playerId" in s}
        assert p1 in by_id, f"Winner P1 should appear in scores: {scores_list}"
        assert p2 in by_id, f"P2 should appear in scores: {scores_list}"
        assert "name" in by_id[p1], f"Each score item must include name: {by_id[p1]}"
        assert "name" in by_id[p2], f"Each score item must include name: {by_id[p2]}"
        assert by_id[p1].get("wins", 0) >= 1, f"Winner must have wins >= 1: {by_id[p1]}"
        assert by_id[p1].get("totalGames", 0) >= 1 and by_id[p2].get("totalGames", 0) >= 1, (
            f"Both players must have totalGames >= 1 after a finished game: {by_id}"
        )

    def test_persistence_after_api_flow(self) -> None:
        """Players, games, and shots are persisted to the database after API calls."""
        self._start_server()
        r1 = httpx.post("http://localhost:3000/register", json={"name": "PersistP1"}, timeout=5.0)
        r2 = httpx.post("http://localhost:3000/register", json={"name": "PersistP2"}, timeout=5.0)
        assert r1.status_code in (200, 201) and r2.status_code in (200, 201)
        p1, p2 = r1.json()["playerId"], r2.json()["playerId"]
        cr = httpx.post("http://localhost:3000/games", json={"playerId": p1}, timeout=5.0)
        assert cr.status_code in (200, 201)
        game_id = cr.json()["gameId"]
        httpx.post(f"http://localhost:3000/games/{game_id}/join", json={"playerId": p2}, timeout=5.0)
        ships1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        ships2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 4, "orientation": "vertical"},
            {"row": 0, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 4, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 8, "length": 2, "orientation": "vertical"},
        ]
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p1, "ships": ships1}, timeout=5.0)
        httpx.post(f"http://localhost:3000/games/{game_id}/place", json={"playerId": p2, "ships": ships2}, timeout=5.0)
        httpx.post(
            f"http://localhost:3000/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 0},
            timeout=5.0,
        )
        conn = sqlite3.connect("/app/data/games.db")
        try:
            cur = conn.execute("SELECT id, name FROM players WHERE id IN (?, ?)", (p1, p2))
            player_rows = cur.fetchall()
            assert len(player_rows) == 2, (
                f"Players table should persist both players; found {len(player_rows)} rows for ids {p1}, {p2}"
            )
            cur = conn.execute(
                "SELECT id FROM games WHERE id = ?",
                (game_id,),
            )
            game_row = cur.fetchone()
            assert game_row is not None, f"Games table should persist game {game_id}"
            cur = conn.execute("SELECT COUNT(*) FROM shots WHERE game_id = ?", (game_id,))
            shot_count = cur.fetchone()[0]
            assert shot_count >= 1, (
                f"Shots table should persist shot history; expected >= 1 shot for game {game_id}, got {shot_count}"
            )
        finally:
            conn.close()

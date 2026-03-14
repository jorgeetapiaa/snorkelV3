"""Tests for milestone 3. Run alone with: pytest tests/test_milestone_3.py"""

import os
import sqlite3
import subprocess
import time

import httpx


class TestMilestone3:
    """Milestone 3: Integrate game API (register, join game, place ships, submit shots, score updates, history)."""

    _server_proc: subprocess.Popen[str] | None = None

    @staticmethod
    def _assert_shot_payload_has_required_keys(payload: dict) -> None:
        """Validate required shot response keys/types for successful API shots."""
        assert "result" in payload, f"shot response missing result: {payload}"
        assert payload["result"] in ("hit", "miss", "sink"), (
            f"shot result must be hit|miss|sink, got: {payload}"
        )
        assert "gameOver" in payload, f"shot response missing gameOver: {payload}"
        assert "winner" in payload, f"shot response missing winner: {payload}"
        assert isinstance(payload["gameOver"], bool), (
            f"gameOver must be boolean, got: {payload}"
        )
        assert payload["winner"] is None or isinstance(payload["winner"], str), (
            f"winner must be null or string, got: {payload}"
        )
        if payload["gameOver"] is False:
            assert payload["winner"] is None, (
                "winner must be null when gameOver is false; "
                f"got payload: {payload}"
            )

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
                    pass
            time.sleep(0.2)
        raise AssertionError(
            "DB must be initialized on server startup before any API request "
            "(expected /app/data/games.db with players/games/shots/scores tables)"
        )

    @classmethod
    def _start_server(cls) -> None:
        if cls._server_proc is not None:
            return
        cls._server_proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env={**os.environ, "PORT": "3000"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(40):
            try:
                r = httpx.get("http://localhost:3000/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except Exception:
                pass
            time.sleep(0.2)
        cls._stop_server()
        raise AssertionError("server did not become healthy in time")

    @classmethod
    def _stop_server(cls) -> None:
        if cls._server_proc is None:
            return
        cls._server_proc.terminate()
        try:
            cls._server_proc.wait(timeout=2)
        except Exception:
            cls._server_proc.kill()
        cls._server_proc = None

    @classmethod
    def teardown_class(cls) -> None:
        cls._stop_server()

    @staticmethod
    def _fleet_p1() -> list[dict[str, int | str]]:
        return [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]

    @staticmethod
    def _fleet_p2() -> list[dict[str, int | str]]:
        return [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
        ]

    @staticmethod
    def _register_player(base_url: str, name: str) -> str:
        response = httpx.post(
            f"{base_url}/register",
            json={"name": name},
            timeout=4.0,
        )
        assert response.status_code == 201, (
            f"POST /register must return 201, got {response.status_code}: {response.text}"
        )
        payload = response.json()
        assert "playerId" in payload, f"register response missing playerId: {payload}"
        assert payload.get("name") == name, f"register response missing name echo: {payload}"
        return payload["playerId"]

    def test_full_api_flow_with_scores_and_history(self) -> None:
        """Register, create/join, place, shoot, verify scores/history/persistence."""
        self._start_server()
        base = "http://localhost:3000"

        p1_id = self._register_player(base, "Player-A")
        p2_id = self._register_player(base, "Player-B")

        game = httpx.post(f"{base}/games", json={"playerId": p1_id}, timeout=4.0)
        assert game.status_code == 201
        assert "application/json" in game.headers.get("content-type", "").lower()
        game_payload = game.json()
        game_id = game_payload["gameId"]
        assert game_payload.get("playerId") == p1_id
        assert game_payload.get("status") == "waiting"

        join = httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2_id}, timeout=4.0)
        assert join.status_code == 200
        assert "application/json" in join.headers.get("content-type", "").lower()
        join_payload = join.json()
        assert join_payload.get("gameId") == game_id
        assert join_payload.get("status") == "active"

        # Wrong-turn and bad-state checks.
        wrong = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p2_id, "row": 0, "col": 0},
            timeout=4.0,
        )
        assert wrong.status_code == 400
        assert "application/json" in wrong.headers.get("content-type", "").lower()

        pl1 = httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1_id, "ships": self._fleet_p1()},
            timeout=4.0,
        )
        pl2 = httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p2_id, "ships": self._fleet_p2()},
            timeout=4.0,
        )
        assert pl1.status_code == 200
        assert pl2.status_code == 200
        assert "application/json" in pl1.headers.get("content-type", "").lower()
        assert "application/json" in pl2.headers.get("content-type", "").lower()

        # Alternate turns and finish game quickly by hitting p2 ships on known cells.
        p2_cells = [
            (0, 6), (1, 6), (2, 6), (3, 6), (4, 6),
            (1, 8), (2, 8), (3, 8), (4, 8),
            (6, 6), (7, 6), (8, 6),
            (6, 8), (7, 8), (8, 8),
            (8, 1), (8, 2),
        ]
        p2_miss_cells = [
            (9, 9), (9, 8), (9, 7), (9, 6), (9, 5), (9, 4), (9, 3), (9, 2), (9, 1),
            (7, 9), (6, 9), (5, 9), (4, 9), (3, 9), (2, 9), (1, 9), (0, 9),
        ]
        p1_won = False
        for idx, (row, col) in enumerate(p2_cells):
            shot = httpx.post(
                f"{base}/games/{game_id}/shots",
                json={"playerId": p1_id, "row": row, "col": col},
                timeout=4.0,
            )
            assert shot.status_code == 200, f"p1 shot failed: {shot.text}"
            assert "application/json" in shot.headers.get("content-type", "").lower()
            data = shot.json()
            self._assert_shot_payload_has_required_keys(data)
            if data.get("gameOver"):
                p1_won = data.get("winner") == p1_id
                break

            # Give p2 deterministic unique misses to keep turn progression legal.
            miss_row, miss_col = p2_miss_cells[idx]
            p2_turn = httpx.post(
                f"{base}/games/{game_id}/shots",
                json={"playerId": p2_id, "row": miss_row, "col": miss_col},
                timeout=4.0,
            )
            assert p2_turn.status_code == 200, f"p2 response: {p2_turn.text}"
            assert "application/json" in p2_turn.headers.get("content-type", "").lower()
            self._assert_shot_payload_has_required_keys(p2_turn.json())

        assert p1_won, "expected p1 to win by sinking all p2 ships"

        game_state = httpx.get(f"{base}/games/{game_id}", timeout=4.0)
        assert game_state.status_code == 200
        assert "application/json" in game_state.headers.get("content-type", "").lower()
        game_state_payload = game_state.json()
        for key in ("gameId", "status", "player1Id", "player2Id"):
            assert key in game_state_payload
        assert game_state_payload.get("player1Id") == p1_id
        assert game_state_payload.get("player2Id") == p2_id

        history = httpx.get(f"{base}/games/{game_id}/history", timeout=4.0)
        assert history.status_code == 200
        assert "application/json" in history.headers.get("content-type", "").lower()
        history_payload = history.json()
        assert "history" in history_payload and isinstance(history_payload["history"], list)
        assert len(history_payload["history"]) >= 1
        first = history_payload["history"][0]
        for key in ("shooterId", "row", "col", "result"):
            assert key in first, f"history item missing {key}: {first}"

        scores = httpx.get(f"{base}/scores", timeout=4.0)
        assert scores.status_code == 200
        assert "application/json" in scores.headers.get("content-type", "").lower()
        score_rows = scores.json().get("scores", [])
        by_id = {row["playerId"]: row for row in score_rows if "playerId" in row}
        assert p1_id in by_id and p2_id in by_id
        assert by_id[p1_id]["name"] == "Player-A"
        assert by_id[p2_id]["name"] == "Player-B"
        assert by_id[p1_id]["wins"] >= 1
        assert by_id[p1_id]["totalGames"] >= 1
        assert by_id[p2_id]["totalGames"] >= 1

        conn = sqlite3.connect("/app/data/games.db")
        try:
            game_row = conn.execute("SELECT id FROM games WHERE id = ?", (game_id,)).fetchone()
            assert game_row is not None
            shots_count = conn.execute(
                "SELECT COUNT(*) FROM shots WHERE game_id = ?",
                (game_id,),
            ).fetchone()[0]
            assert shots_count >= 1
            winner_score = conn.execute(
                "SELECT wins, total_games FROM scores WHERE player_id = ?",
                (p1_id,),
            ).fetchone()
            loser_score = conn.execute(
                "SELECT wins, total_games FROM scores WHERE player_id = ?",
                (p2_id,),
            ).fetchone()
            assert winner_score is not None, "Winner score row missing in scores table"
            assert loser_score is not None, "Loser score row missing in scores table"
            assert winner_score[0] >= 1, f"Expected winner wins>=1, got {winner_score[0]}"
            assert winner_score[1] >= 1, (
                f"Expected winner total_games>=1, got {winner_score[1]}"
            )
            assert loser_score[1] >= 1, f"Expected loser total_games>=1, got {loser_score[1]}"
        finally:
            conn.close()

    def test_json_404_responses(self) -> None:
        """Unknown game endpoints return JSON 404 responses."""
        self._start_server()
        base = "http://localhost:3000"
        for method, path in (
            (httpx.get, "/games/does-not-exist"),
            (httpx.get, "/games/does-not-exist/history"),
            (httpx.post, "/games/does-not-exist/join"),
        ):
            if method is httpx.post:
                response = method(f"{base}{path}", json={"playerId": "missing"}, timeout=4.0)
            else:
                response = method(f"{base}{path}", timeout=4.0)
            assert response.status_code == 404
            assert "application/json" in response.headers.get("content-type", "").lower()

    def test_join_full_game_returns_400_or_404(self) -> None:
        """Joining a game that already has two players returns 400 or 404."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Full-A")
        p2 = self._register_player(base, "Full-B")
        p3 = self._register_player(base, "Full-C")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        ok = httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        assert ok.status_code == 200
        assert "application/json" in ok.headers.get("content-type", "").lower()
        full = httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p3}, timeout=4.0)
        assert full.status_code in (400, 404), (
            f"Expected 400/404 when joining full game, got {full.status_code}"
        )
        assert "application/json" in full.headers.get("content-type", "").lower()

    def test_shots_player_not_in_game_returns_404(self) -> None:
        """Shooting with a player not participating in the game returns 404."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Shot-A")
        p2 = self._register_player(base, "Shot-B")
        p3 = self._register_player(base, "Shot-C")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": self._fleet_p1()},
            timeout=4.0,
        )
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p2, "ships": self._fleet_p2()},
            timeout=4.0,
        )
        response = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p3, "row": 0, "col": 0},
            timeout=4.0,
        )
        assert response.status_code == 404, (
            f"Expected 404 for player not in game, got {response.status_code}"
        )
        assert "application/json" in response.headers.get("content-type", "").lower()

    def test_shots_missing_game_returns_404(self) -> None:
        """POST /shots to a non-existent game ID returns 404."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Shot-Ghost")
        response = httpx.post(
            f"{base}/games/does-not-exist/shots",
            json={"playerId": p1, "row": 0, "col": 0},
            timeout=4.0,
        )
        assert response.status_code == 404, (
            f"Expected 404 for shots to missing game, got "
            f"{response.status_code}"
        )
        assert "application/json" in response.headers.get("content-type", "").lower()

    def test_api_rejects_invalid_placement_with_400(self) -> None:
        """API returns 400 for invalid placement payloads (overlap/touching/out-of-bounds)."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Place-A")
        p2 = self._register_player(base, "Place-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        invalid = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 0, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        response = httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": invalid},
            timeout=4.0,
        )
        assert response.status_code == 400, (
            f"Expected 400 for invalid placement, got {response.status_code}"
        )
        assert "application/json" in response.headers.get("content-type", "").lower()

    def test_api_rejects_invalid_orientation_diag(self) -> None:
        """API returns 400 when a ship orientation is invalid (e.g., orientation='diag')."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Orient-A")
        p2 = self._register_player(base, "Orient-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        invalid_orientation = [
            {"row": 0, "col": 0, "length": 5, "orientation": "diag"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        response = httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": invalid_orientation},
            timeout=4.0,
        )
        assert response.status_code == 400, (
            f"Expected 400 for invalid orientation 'diag', got {response.status_code}"
        )
        assert "application/json" in response.headers.get("content-type", "").lower()

    def test_turn_order_violation_after_placements_returns_400(self) -> None:
        """After both placements, shooting twice in a row by same player returns 400."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Turn-A")
        p2 = self._register_player(base, "Turn-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": self._fleet_p1()},
            timeout=4.0,
        )
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p2, "ships": self._fleet_p2()},
            timeout=4.0,
        )
        first = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 6},
            timeout=4.0,
        )
        assert first.status_code == 200
        assert "application/json" in first.headers.get("content-type", "").lower()
        second = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 1, "col": 6},
            timeout=4.0,
        )
        assert second.status_code == 400, (
            f"Expected 400 for turn-order violation, got {second.status_code}"
        )
        assert "application/json" in second.headers.get("content-type", "").lower()

    def test_duplicate_shot_after_turn_rotation_returns_400(self) -> None:
        """Shooting the same cell again on a valid turn returns 400."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Dup-A")
        p2 = self._register_player(base, "Dup-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": self._fleet_p1()},
            timeout=4.0,
        )
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p2, "ships": self._fleet_p2()},
            timeout=4.0,
        )

        first = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 6},
            timeout=4.0,
        )
        assert first.status_code == 200
        self._assert_shot_payload_has_required_keys(first.json())

        p2_first = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 9},
            timeout=4.0,
        )
        assert p2_first.status_code == 200
        self._assert_shot_payload_has_required_keys(p2_first.json())

        p1_second = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 1, "col": 6},
            timeout=4.0,
        )
        assert p1_second.status_code == 200
        self._assert_shot_payload_has_required_keys(p1_second.json())

        # P2 tries to shoot (9,9) again - duplicate; turn should not advance.
        duplicate = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 9},
            timeout=4.0,
        )
        assert duplicate.status_code == 400, (
            f"Expected 400 for duplicate shot, got {duplicate.status_code}"
        )
        assert "application/json" in duplicate.headers.get("content-type", "").lower()

        # Turn should not advance on duplicate; P2 retry on different cell should succeed.
        still_p2_turn = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 8},
            timeout=4.0,
        )
        assert still_p2_turn.status_code == 200, (
            "Turn should not advance on duplicate-shot rejection; "
            f"P2 retry should succeed, got {still_p2_turn.status_code}: {still_p2_turn.text}"
        )
        self._assert_shot_payload_has_required_keys(still_p2_turn.json())

    def test_successful_shot_always_includes_gameover_and_winner(self) -> None:
        """Every successful shot response includes gameOver and winner keys with valid semantics."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Keys-A")
        p2 = self._register_player(base, "Keys-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": self._fleet_p1()},
            timeout=4.0,
        )
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p2, "ships": self._fleet_p2()},
            timeout=4.0,
        )

        first = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 6},
            timeout=4.0,
        )
        assert first.status_code == 200
        self._assert_shot_payload_has_required_keys(first.json())

        second = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p2, "row": 9, "col": 9},
            timeout=4.0,
        )
        assert second.status_code == 200
        self._assert_shot_payload_has_required_keys(second.json())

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
                text=True,
            )
            self._wait_for_db_initialized_without_http(timeout_sec=6.0)
        finally:
            self._stop_server_proc(proc)

    def test_db_initialization_is_idempotent_on_startup(self) -> None:
        """Restarting the server preserves existing DB data and still becomes healthy."""
        port = 3101
        base = f"http://localhost:{port}"
        proc1 = None
        proc2 = None
        try:
            env = {"PORT": str(port), **os.environ}
            proc1 = subprocess.Popen(
                ["node", "server.js"],
                cwd="/app",
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in range(30):
                try:
                    r = httpx.get(f"{base}/health", timeout=1.0)
                    if r.status_code == 200:
                        break
                except Exception:
                    pass
                time.sleep(0.2)
            else:
                raise AssertionError("Server did not become ready")
            reg = httpx.post(f"{base}/register", json={"name": "IdemInitPlayer"}, timeout=5.0)
            assert reg.status_code in (200, 201), (
                f"Initial register on first startup failed: {reg.status_code} {reg.text}"
            )
            player_id = reg.json().get("playerId")
            assert player_id, f"Register response must include playerId: {reg.text}"

            self._stop_server_proc(proc1)
            proc1 = None

            proc2 = subprocess.Popen(
                ["node", "server.js"],
                cwd="/app",
                env={"PORT": str(port), **os.environ},
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in range(30):
                try:
                    r = httpx.get(f"{base}/health", timeout=1.0)
                    if r.status_code == 200:
                        break
                except Exception:
                    pass
                time.sleep(0.2)
            else:
                raise AssertionError("Server did not become ready on restart")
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

    def test_shots_before_both_place_return_400(self) -> None:
        """POST /games/:id/shots returns 400 when both players have not yet placed ships."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "ShotPlace-A")
        p2 = self._register_player(base, "ShotPlace-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": self._fleet_p1()},
            timeout=4.0,
        )
        # P2 has not placed; P1 tries to fire
        shot = httpx.post(
            f"{base}/games/{game_id}/shots",
            json={"playerId": p1, "row": 0, "col": 0},
            timeout=4.0,
        )
        assert shot.status_code == 400, (
            f"Shot before both players place must return 400, got {shot.status_code}: {shot.text}"
        )
        assert "application/json" in shot.headers.get("content-type", "").lower()

    def test_place_rejects_diagonal_adjacent(self) -> None:
        """POST /games/:id/place returns 400 when ships are diagonally adjacent."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Diag-A")
        p2 = self._register_player(base, "Diag-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        diagonal_adjacent = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 1, "col": 5, "length": 4, "orientation": "horizontal"},
            {"row": 3, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 5, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 7, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        response = httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": diagonal_adjacent},
            timeout=4.0,
        )
        assert response.status_code == 400, (
            f"Place with diagonally adjacent ships must return 400, got {response.status_code}"
        )
        assert "application/json" in response.headers.get("content-type", "").lower()

    def test_place_rejects_invalid_fleet_or_bounds(self) -> None:
        """POST /games/:id/place returns 400 for wrong fleet (lengths/count) or out-of-bounds."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Fleet-A")
        p2 = self._register_player(base, "Fleet-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        wrong_count = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
        ]
        response = httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": wrong_count},
            timeout=4.0,
        )
        assert response.status_code == 400, (
            f"Place with wrong ship count must return 400, got {response.status_code}"
        )
        out_of_bounds = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 9, "col": 0, "length": 2, "orientation": "vertical"},
        ]
        response2 = httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": out_of_bounds},
            timeout=4.0,
        )
        assert response2.status_code == 400, (
            f"Place with out-of-bounds ship must return 400, got {response2.status_code}"
        )
        assert "application/json" in response2.headers.get("content-type", "").lower()

    def test_game_status_finished_after_game_over(self) -> None:
        """After gameOver true, GET /games/:id status is exactly 'finished'."""
        self._start_server()
        base = "http://localhost:3000"
        p1 = self._register_player(base, "Status-A")
        p2 = self._register_player(base, "Status-B")
        game_id = httpx.post(f"{base}/games", json={"playerId": p1}, timeout=4.0).json()["gameId"]
        httpx.post(f"{base}/games/{game_id}/join", json={"playerId": p2}, timeout=4.0)
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p1, "ships": self._fleet_p1()},
            timeout=4.0,
        )
        httpx.post(
            f"{base}/games/{game_id}/place",
            json={"playerId": p2, "ships": self._fleet_p2()},
            timeout=4.0,
        )
        # P2 fleet: (0,6)-(4,6), (1,8)-(4,8), (6,6)-(8,6), (6,8)-(8,8), (8,1)-(8,2)
        p2_cells = [
            (0, 6), (1, 6), (2, 6), (3, 6), (4, 6),
            (6, 6), (7, 6), (8, 6),
            (1, 8), (2, 8), (3, 8), (4, 8),
            (6, 8), (7, 8), (8, 8),
            (8, 1), (8, 2),
        ]
        p2_miss_cells = [
            (9, 9), (9, 8), (9, 7), (9, 6), (9, 5), (9, 4), (9, 3), (9, 2), (9, 1),
            (7, 9), (6, 9), (5, 9), (4, 9), (3, 9), (2, 9), (1, 9), (0, 9),
        ]
        saw_game_over = False
        for idx, (row, col) in enumerate(p2_cells):
            shot = httpx.post(
                f"{base}/games/{game_id}/shots",
                json={"playerId": p1, "row": row, "col": col},
                timeout=4.0,
            )
            assert shot.status_code == 200, f"Shot ({row},{col}) failed: {shot.text}"
            if shot.json().get("gameOver") is True:
                saw_game_over = True
                break
            miss_row, miss_col = p2_miss_cells[idx]
            httpx.post(
                f"{base}/games/{game_id}/shots",
                json={"playerId": p2, "row": miss_row, "col": miss_col},
                timeout=4.0,
            )
        assert saw_game_over, "Expected to reach gameOver true"
        game_r = httpx.get(f"{base}/games/{game_id}", timeout=4.0)
        assert game_r.status_code == 200, f"GET /games/:id failed: {game_r.text}"
        assert game_r.json().get("status") == "finished", (
            f"Finished game must report status 'finished': {game_r.json()}"
        )

    def test_server_respects_port_override(self) -> None:
        """Server starts on overridden PORT environment variable, not only default 3000."""
        env = {**os.environ, "PORT": "3123"}
        proc = subprocess.Popen(
            ["node", "server.js"],
            cwd="/app",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            for _ in range(30):
                try:
                    health = httpx.get("http://localhost:3123/health", timeout=1.0)
                    if health.status_code == 200:
                        break
                except Exception:
                    pass
                time.sleep(0.2)
            else:
                raise AssertionError("Server did not respond on overridden PORT=3123")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                proc.kill()

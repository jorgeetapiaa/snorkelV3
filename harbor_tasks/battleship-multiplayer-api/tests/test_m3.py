"""Tests for milestone 3. Run this file alone to verify only milestone 3: pytest tests/test_m3.py"""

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

    def test_server_starts(self) -> None:
        """Server starts and responds to health or root."""
        self._start_server()
        port = 3000
        try:
            r = httpx.get(f"http://localhost:{port}/health", timeout=2.0)
            assert r.status_code == 200, f"Expected 200 from /health, got {r.status_code}"
        except Exception:
            r = httpx.get(f"http://localhost:{port}/", timeout=2.0)
            assert r.status_code in (200, 404), f"Server did not respond: {r.status_code}"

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
        game_id = game_data["gameId"]
        jr = httpx.post(
            f"http://localhost:3000/games/{game_id}/join",
            json={"playerId": p2},
            timeout=5.0,
        )
        assert jr.status_code == 200, f"Join game failed: {jr.status_code} {jr.text}"
        join_data = jr.json()
        assert join_data.get("status") == "active" or "Joined" in str(join_data), (
            f"Join response should indicate active: {join_data}"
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
        """GET /scores returns 200 and body contains scores array."""
        self._start_server()
        r = httpx.get("http://localhost:3000/scores", timeout=5.0)
        assert r.status_code == 200, f"GET /scores failed: {r.status_code} {r.text}"
        data = r.json()
        assert "scores" in data, f"Response must contain 'scores' key: {data}"
        assert isinstance(data["scores"], list), "scores must be an array"

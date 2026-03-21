"""Tests for milestone 2. Run alone with: pytest tests/test_milestone_2.py"""

import httpx

from conftest import API_BASE, _create_game


class TestMilestone2:
    """Milestone 2: Full Minesweeper API."""

    def test_reveal_invalid_bounds(self, server) -> None:
        """POST /games/:gameId/reveal returns 400 for out-of-bounds."""
        game_id = _create_game()
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 16, "col": 0},
            timeout=4.0,
        )
        assert r.status_code == 400
        assert "application/json" in r.headers.get("content-type", "").lower()

    def test_reveal_accepts_valid(self, server) -> None:
        """POST /games/:gameId/reveal accepts row/col 0-15."""
        game_id = _create_game()
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 0, "col": 15},
            timeout=4.0,
        )
        assert r.status_code == 200
        data = r.json()
        assert "board" in data

    def test_flag_toggle(self, server) -> None:
        """POST /games/:gameId/flag toggles flag on hidden cell."""
        game_id = _create_game()
        httpx.post(f"{API_BASE}/games/{game_id}/reveal", json={"row": 8, "col": 8}, timeout=4.0)
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/flag",
            json={"row": 0, "col": 0},
            timeout=4.0,
        )
        assert r.status_code == 200
        data = r.json()
        assert "board" in data
        board = data["board"]
        assert board[0][0] == -2

    def test_flag_revealed_returns_400(self, server) -> None:
        """POST /games/:gameId/flag returns 400 for revealed cell."""
        game_id = _create_game()
        httpx.post(f"{API_BASE}/games/{game_id}/reveal", json={"row": 8, "col": 8}, timeout=4.0)
        board_r = httpx.get(f"{API_BASE}/games/{game_id}/board", timeout=4.0)
        board = board_r.json()["board"]
        revealed = None
        for r in range(16):
            for c in range(16):
                if board[r][c] >= 0:
                    revealed = (r, c)
                    break
            if revealed:
                break
        if revealed:
            rr = httpx.post(
                f"{API_BASE}/games/{game_id}/flag",
                json={"row": revealed[0], "col": revealed[1]},
                timeout=4.0,
            )
            assert rr.status_code == 400

    def test_reveal_flagged_returns_400(self, server) -> None:
        """POST /games/:gameId/reveal returns 400 for flagged cell."""
        game_id = _create_game()
        httpx.post(f"{API_BASE}/games/{game_id}/reveal", json={"row": 8, "col": 8}, timeout=4.0)
        httpx.post(f"{API_BASE}/games/{game_id}/flag", json={"row": 0, "col": 0}, timeout=4.0)
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 0, "col": 0},
            timeout=4.0,
        )
        assert r.status_code == 400

    def test_reveal_missing_game_404(self, server) -> None:
        """POST /games/:gameId/reveal returns 404 for missing game."""
        r = httpx.post(
            f"{API_BASE}/games/nonexistent/reveal",
            json={"row": 0, "col": 0},
            timeout=4.0,
        )
        assert r.status_code == 404

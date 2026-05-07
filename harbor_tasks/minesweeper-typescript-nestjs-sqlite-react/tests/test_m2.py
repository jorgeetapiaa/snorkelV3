"""Tests for milestone 2. Run alone with: pytest tests/test_m2.py"""

from collections import deque
from typing import Any

import httpx
import pytest

from common_minesweeper import API_BASE, _create_game, ledger_text

ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def publish_milestone2_report() -> None:
    """Print milestone 2 configuration and ledger summary."""
    print("\nminesweeper_m2 phase=reveal+flag_api")
    yield
    print("\nminesweeper_m2_ledger")
    print(ledger_text(ROWS))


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

    def test_flag_invalid_bounds(self, server) -> None:
        """POST /games/:gameId/flag returns 400 for out-of-bounds."""
        game_id = _create_game()
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/flag",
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

    def test_reveal_flow(self, server) -> None:
        """POST /games/:gameId/reveal works and returns board, gameOver, won, lost."""
        game_id = _create_game()
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 8, "col": 8},
            timeout=4.0,
        )
        assert r.status_code == 200
        data = r.json()
        assert "board" in data
        assert "gameOver" in data
        assert "won" in data
        assert "lost" in data
        assert isinstance(data["gameOver"], bool)
        assert data["board"][8][8] >= 0, "first reveal must always be safe"

    def test_first_reveal_safety(self, server) -> None:
        """First reveal at deterministic cells never loses (first-reveal safety contract).

        Each click cell is paired with a fixed PRNG seed so the entire test is
        reproducible: no unseeded boards, no probabilistic coverage window. An
        implementation that omits mine relocation will fail deterministically
        whenever the seeded board places a mine at the chosen cell.
        """
        cells = [
            (0, 0), (0, 15), (15, 0), (15, 15),
            (8, 8), (1, 1), (14, 14), (3, 7),
            (12, 4), (5, 10), (9, 2), (2, 13),
            (7, 5), (10, 11), (4, 0), (11, 15),
            (6, 6), (13, 9), (0, 8), (15, 7),
        ]
        seeds = [
            1, 2, 3, 5, 7, 11, 13, 17, 19, 23,
            29, 31, 37, 41, 43, 47, 53, 59, 61, 67,
        ]
        for (row, col), seed in zip(cells, seeds, strict=True):
            game_id = _create_game(seed=seed)
            r = httpx.post(
                f"{API_BASE}/games/{game_id}/reveal",
                json={"row": row, "col": col},
                timeout=4.0,
            )
            assert r.status_code == 200
            data = r.json()
            assert data["board"][row][col] >= 0
            assert data["lost"] is False

    def test_zero_cascade_reveal(self, server) -> None:
        """Revealing a zero-adjacent cell flood-fills the connected zero region.

        Uses a fixed seed so the board is deterministic. Walks hidden cells in
        row-major order, takes the first reveal that opens more than one cell,
        and then BFS-walks the response board: every cell reachable from the
        clicked cell through connected zero-adjacent cells (plus the numbered
        border) must be revealed (>= 0) in the same response. This rejects
        implementations that only expose the clicked cell's immediate
        neighbours instead of running a full flood-fill.
        """
        game_id = _create_game(seed=9)
        for row in range(16):
            for col in range(16):
                board_before = httpx.get(
                    f"{API_BASE}/games/{game_id}/board", timeout=4.0
                ).json()["board"]
                if board_before[row][col] != -1:
                    continue
                revealed_before = sum(1 for br in board_before for v in br if v >= 0)
                r = httpx.post(
                    f"{API_BASE}/games/{game_id}/reveal",
                    json={"row": row, "col": col},
                    timeout=4.0,
                )
                if r.status_code != 200:
                    continue
                board_after = r.json()["board"]
                revealed_after = sum(1 for br in board_after for v in br if v >= 0)
                if revealed_after - revealed_before > 1:
                    assert board_after[row][col] == 0, (
                        "Cascade expansion must originate from a zero-adjacent cell"
                    )
                    visited: set[tuple[int, int]] = set()
                    queue: deque[tuple[int, int]] = deque([(row, col)])
                    while queue:
                        cr, cc = queue.popleft()
                        if (cr, cc) in visited:
                            continue
                        visited.add((cr, cc))
                        assert board_after[cr][cc] >= 0, (
                            f"Cell ({cr},{cc}) reachable through zero-adjacent "
                            f"cells must be revealed; got {board_after[cr][cc]}"
                        )
                        if board_after[cr][cc] == 0:
                            for dr in (-1, 0, 1):
                                for dc in (-1, 0, 1):
                                    if dr == 0 and dc == 0:
                                        continue
                                    nr, nc = cr + dr, cc + dc
                                    if (
                                        0 <= nr < 16
                                        and 0 <= nc < 16
                                        and (nr, nc) not in visited
                                    ):
                                        queue.append((nr, nc))
                    assert len(visited) > 1, (
                        "Zero-cell cascade must reveal more than the clicked cell"
                    )
                    return
        raise AssertionError(
            "Expected a reveal that cascades multiple cells in one response"
        )

    def test_api_win_loss_state_consistency(self, server) -> None:
        """Game terminal state from reveal endpoint matches GET /games/:id state."""
        game_id = _create_game()
        board = httpx.get(f"{API_BASE}/games/{game_id}/board", timeout=4.0).json()["board"]
        hidden_cells = [(r, c) for r in range(16) for c in range(16) if board[r][c] == -1]

        final = None
        for row, col in hidden_cells:
            reveal = httpx.post(
                f"{API_BASE}/games/{game_id}/reveal",
                json={"row": row, "col": col},
                timeout=4.0,
            )
            if reveal.status_code != 200:
                continue
            data = reveal.json()
            if data.get("gameOver"):
                final = data
                break

        assert final is not None, "Expected game to reach terminal state"
        game_status = httpx.get(f"{API_BASE}/games/{game_id}", timeout=4.0)
        assert game_status.status_code == 200
        status_json = game_status.json()
        expected_state = "won" if final["won"] else "lost"
        assert status_json["state"] == expected_state

    def test_flag_toggle(self, server) -> None:
        """POST /games/:gameId/flag toggles hidden cell to flagged and back."""
        game_id = _create_game()
        httpx.post(f"{API_BASE}/games/{game_id}/reveal", json={"row": 8, "col": 8}, timeout=4.0)
        board = httpx.get(f"{API_BASE}/games/{game_id}/board", timeout=4.0).json()["board"]
        hidden = next(
            (r, c) for r in range(16) for c in range(16) if board[r][c] == -1
        )
        first = httpx.post(
            f"{API_BASE}/games/{game_id}/flag",
            json={"row": hidden[0], "col": hidden[1]},
            timeout=4.0,
        )
        assert first.status_code == 200
        first_data = first.json()
        assert "board" in first_data
        assert first_data["board"][hidden[0]][hidden[1]] == -2

        second = httpx.post(
            f"{API_BASE}/games/{game_id}/flag",
            json={"row": hidden[0], "col": hidden[1]},
            timeout=4.0,
        )
        assert second.status_code == 200
        second_data = second.json()
        assert "board" in second_data
        assert second_data["board"][hidden[0]][hidden[1]] == -1

    def test_reveal_already_revealed_returns_400(self, server) -> None:
        """POST /games/:gameId/reveal returns 400 for already revealed cell."""
        game_id = _create_game()
        first = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 0, "col": 0},
            timeout=4.0,
        )
        assert first.status_code == 200
        second = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": 0, "col": 0},
            timeout=4.0,
        )
        assert second.status_code == 400
        assert "application/json" in second.headers.get("content-type", "").lower()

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
        assert revealed is not None, "Expected at least one revealed cell"
        rr = httpx.post(
            f"{API_BASE}/games/{game_id}/flag",
            json={"row": revealed[0], "col": revealed[1]},
            timeout=4.0,
        )
        assert rr.status_code == 400
        assert "application/json" in rr.headers.get("content-type", "").lower()

    def test_reveal_flagged_returns_400(self, server) -> None:
        """POST /games/:gameId/reveal returns 400 for flagged cell."""
        game_id = _create_game(seed=1)
        httpx.post(f"{API_BASE}/games/{game_id}/reveal", json={"row": 8, "col": 8}, timeout=4.0)
        board = httpx.get(f"{API_BASE}/games/{game_id}/board", timeout=4.0).json()["board"]
        hidden = next(
            (r, c) for r in range(16) for c in range(16) if board[r][c] == -1
        )
        assert board[hidden[0]][hidden[1]] == -1, "Cell must be hidden before flagging"
        flag_r = httpx.post(
            f"{API_BASE}/games/{game_id}/flag",
            json={"row": hidden[0], "col": hidden[1]},
            timeout=4.0,
        )
        assert flag_r.status_code == 200
        assert flag_r.json()["board"][hidden[0]][hidden[1]] == -2
        r = httpx.post(
            f"{API_BASE}/games/{game_id}/reveal",
            json={"row": hidden[0], "col": hidden[1]},
            timeout=4.0,
        )
        assert r.status_code == 400
        assert "application/json" in r.headers.get("content-type", "").lower()

    def test_reveal_missing_game_404(self, server) -> None:
        """POST /games/:gameId/reveal returns 404 for missing game."""
        r = httpx.post(
            f"{API_BASE}/games/nonexistent/reveal",
            json={"row": 0, "col": 0},
            timeout=4.0,
        )
        assert r.status_code == 404
        assert "application/json" in r.headers.get("content-type", "").lower()

    def test_flag_missing_game_404(self, server) -> None:
        """POST /games/:gameId/flag returns 404 JSON for missing game."""
        r = httpx.post(
            f"{API_BASE}/games/nonexistent/flag",
            json={"row": 0, "col": 0},
            timeout=4.0,
        )
        assert r.status_code == 404
        assert "application/json" in r.headers.get("content-type", "").lower()

    def test_invalid_json_payloads_return_400_json(self, server) -> None:
        """Reveal/flag reject non-integer coordinates with JSON 400."""
        game_id = _create_game()
        for route in ("reveal", "flag"):
            r = httpx.post(
                f"{API_BASE}/games/{game_id}/{route}",
                json={"row": "1", "col": None},
                timeout=4.0,
            )
            assert r.status_code == 400
            assert "application/json" in r.headers.get("content-type", "").lower()

    def test_invalid_game_state_returns_400_json(self, server) -> None:
        """Reveal/flag reject moves after game is over."""
        game_id = _create_game()
        board = httpx.get(f"{API_BASE}/games/{game_id}/board", timeout=4.0).json()["board"]
        hidden_cells = [(r, c) for r in range(16) for c in range(16) if board[r][c] == -1]
        for row, col in hidden_cells:
            response = httpx.post(
                f"{API_BASE}/games/{game_id}/reveal",
                json={"row": row, "col": col},
                timeout=4.0,
            )
            if response.status_code != 200:
                continue
            data = response.json()
            if data.get("gameOver"):
                for route in ("reveal", "flag"):
                    r = httpx.post(
                        f"{API_BASE}/games/{game_id}/{route}",
                        json={"row": 0, "col": 0},
                        timeout=4.0,
                    )
                    assert r.status_code == 400
                    assert "application/json" in r.headers.get("content-type", "").lower()
                return
        assert False, "Expected game to reach gameOver after repeated reveals"

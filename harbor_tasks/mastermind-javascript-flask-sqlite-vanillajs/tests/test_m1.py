"""Tests for milestone 1: game engine, SQLite, Flask API."""

import importlib.util
import random
import sqlite3
from pathlib import Path

import httpx
import pytest

from conftest import API_BASE, _engine_path


def _load_engine():
    path = _engine_path()
    assert path.exists(), "Expected /app/game_engine.py or /app/src/game_engine.py"
    spec = importlib.util.spec_from_file_location("mastermind_engine", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _secret_for_seed(seed: int) -> list[int]:
    return random.Random(seed).choices(range(6), k=4)


class TestMilestone1Engine:
    """Milestone 1: Python engine exports and logic."""

    def test_game_engine_file_exists(self) -> None:
        """Game engine module exists at required path."""
        assert _engine_path().exists()

    def test_create_game_returns_id(self) -> None:
        """create_game returns a non-empty id string."""
        ge = _load_engine()
        ge.init_db()
        g = ge.create_game(seed=99)
        assert "id" in g and isinstance(g["id"], str) and len(g["id"]) > 0

    def test_submit_guess_winning_code(self) -> None:
        """submit_guess returns exact=4 and won when guess matches seeded secret."""
        ge = _load_engine()
        ge.init_db()
        seed = 42
        secret = _secret_for_seed(seed)
        g = ge.create_game(seed=seed)
        r = ge.submit_guess(g["id"], list(secret))
        assert r["exact"] == 4
        assert r["partial"] == 0
        assert r["game_over"] is True
        assert r["won"] is True
        assert r["guess_count"] == 1

    def test_invalid_guess_raises(self) -> None:
        """Invalid guess length or color raises without finishing the game early."""
        ge = _load_engine()
        ge.init_db()
        g = ge.create_game(seed=2)
        with pytest.raises(ValueError):
            ge.submit_guess(g["id"], [0, 1, 2])
        with pytest.raises(ValueError):
            ge.submit_guess(g["id"], [0, 1, 2, 9])
        r = ge.submit_guess(g["id"], _secret_for_seed(2))
        assert r["guess_count"] == 1

    def test_finished_game_rejects_guess(self) -> None:
        """Guesses after win raise ValueError."""
        ge = _load_engine()
        ge.init_db()
        g = ge.create_game(seed=3)
        secret = _secret_for_seed(3)
        ge.submit_guess(g["id"], list(secret))
        with pytest.raises(ValueError, match="finished|already"):
            ge.submit_guess(g["id"], [0, 0, 0, 0])


class TestMilestone1Server:
    """Milestone 1: HTTP API and database."""

    def test_data_directory_and_db_exist(self, server) -> None:
        """SQLite database exists at /app/data/games.db."""
        assert Path("/app/data").is_dir()
        assert Path("/app/data/games.db").exists()

    def test_required_tables_snake_case(self, server) -> None:
        """games and guesses tables exist with snake_case columns."""
        conn = sqlite3.connect("/app/data/games.db")
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
            names = {r[0] for r in rows}
            assert "games" in names
            assert "guesses" in names
            info = conn.execute("PRAGMA table_info(games)").fetchall()
            cols = {r[1] for r in info}
            for c in ("id", "secret_json", "state", "max_guesses", "guess_count"):
                assert c in cols
            ginfo = conn.execute("PRAGMA table_info(guesses)").fetchall()
            gcols = {r[1] for r in ginfo}
            for c in ("game_id", "guess_index", "guess_json", "exact", "partial"):
                assert c in gcols
        finally:
            conn.close()

    def test_health(self, server) -> None:
        """GET /health returns 200."""
        r = httpx.get(f"{API_BASE}/health", timeout=4.0)
        assert r.status_code == 200

    def test_post_games_seeded(self, server) -> None:
        """POST /games with seed returns 201 and camelCase fields without secret."""
        r = httpx.post(f"{API_BASE}/games", json={"seed": 100}, timeout=4.0)
        assert r.status_code == 201
        data = r.json()
        assert data.get("codeLength") == 4
        assert data.get("maxGuesses") == 10
        assert "gameId" in data
        assert "secret" not in data

    def test_partial_feedback_multiset_via_api(self, server) -> None:
        """Partial pegs use multiset rule (seed 42 secret [3,0,1,1])."""
        cr = httpx.post(f"{API_BASE}/games", json={"seed": 42}, timeout=4.0)
        gid = cr.json()["gameId"]
        gr = httpx.post(
            f"{API_BASE}/games/{gid}/guesses",
            json={"guess": [1, 3, 0, 1]},
            timeout=4.0,
        )
        assert gr.status_code == 200
        body = gr.json()
        assert body.get("exact") == 1
        assert body.get("partial") == 3

    def test_post_guess_and_get_game(self, server) -> None:
        """POST guess and GET game return consistent camelCase JSON."""
        secret = _secret_for_seed(200)
        cr = httpx.post(f"{API_BASE}/games", json={"seed": 200}, timeout=4.0)
        gid = cr.json()["gameId"]
        gr = httpx.post(
            f"{API_BASE}/games/{gid}/guesses",
            json={"guess": secret},
            timeout=4.0,
        )
        assert gr.status_code == 200
        body = gr.json()
        assert body.get("exact") == 4
        assert body.get("gameOver") is True
        assert body.get("won") is True
        assert body.get("guessCount") == 1
        st = httpx.get(f"{API_BASE}/games/{gid}", timeout=4.0)
        assert st.status_code == 200
        sg = st.json()
        assert sg.get("secret") == secret
        assert len(sg.get("guesses", [])) == 1

    def test_invalid_guess_400_no_row(self, server) -> None:
        """Invalid guess returns 400 and does not append a guess row."""
        cr = httpx.post(f"{API_BASE}/games", json={"seed": 201}, timeout=4.0)
        gid = cr.json()["gameId"]
        before = httpx.get(f"{API_BASE}/games/{gid}", timeout=4.0).json()["guessCount"]
        bad = httpx.post(
            f"{API_BASE}/games/{gid}/guesses",
            json={"guess": [0, 1, 2]},
            timeout=4.0,
        )
        assert bad.status_code == 400
        after = httpx.get(f"{API_BASE}/games/{gid}", timeout=4.0).json()["guessCount"]
        assert after == before

    def test_get_game_404(self, server) -> None:
        """GET unknown game returns 404."""
        r = httpx.get(f"{API_BASE}/games/nonexistent-game-id-xyz", timeout=4.0)
        assert r.status_code == 404

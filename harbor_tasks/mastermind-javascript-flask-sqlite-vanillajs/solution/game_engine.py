"""Mastermind game engine with SQLite persistence."""
from __future__ import annotations

import json
import random
import sqlite3
import uuid
from collections import Counter
from pathlib import Path

CODE_LENGTH = 4
NUM_COLORS = 6
MAX_GUESSES = 10
DB_PATH = Path("/app/data/games.db")


def _score_feedback(secret: list[int], guess: list[int]) -> tuple[int, int]:
    exact = sum(1 for a, b in zip(secret, guess) if a == b)
    s_rem: list[int] = []
    g_rem: list[int] = []
    for a, b in zip(secret, guess):
        if a != b:
            s_rem.append(a)
            g_rem.append(b)
    sc = Counter(s_rem)
    gc = Counter(g_rem)
    partial = sum(min(gc[k], sc[k]) for k in gc)
    return exact, partial


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = _connect()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS games (
                id TEXT PRIMARY KEY,
                secret_json TEXT NOT NULL,
                state TEXT NOT NULL,
                max_guesses INTEGER NOT NULL,
                guess_count INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS guesses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id TEXT NOT NULL,
                guess_index INTEGER NOT NULL,
                guess_json TEXT NOT NULL,
                exact INTEGER NOT NULL,
                partial INTEGER NOT NULL,
                FOREIGN KEY (game_id) REFERENCES games(id)
            );
            CREATE INDEX IF NOT EXISTS idx_guesses_game ON guesses(game_id);
            """
        )
        conn.commit()
    finally:
        conn.close()


def create_game(seed: int | None = None) -> dict:
    init_db()
    game_id = str(uuid.uuid4())
    rng = random.Random(seed) if seed is not None else random.Random()
    secret = rng.choices(range(NUM_COLORS), k=CODE_LENGTH)
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO games (id, secret_json, state, max_guesses, guess_count) VALUES (?, ?, ?, ?, 0)",
            (game_id, json.dumps(secret), "active", MAX_GUESSES),
        )
        conn.commit()
    finally:
        conn.close()
    return {"id": game_id}


def submit_guess(game_id: str, guess: list[int]) -> dict:
    if not isinstance(guess, list) or len(guess) != CODE_LENGTH:
        raise ValueError("Guess must be a list of four integers")
    if not all(isinstance(x, int) and 0 <= x < NUM_COLORS for x in guess):
        raise ValueError("Each color must be an integer from 0 to 5")

    init_db()
    conn = _connect()
    try:
        row = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
        if row is None:
            raise ValueError("Game not found")
        state = row["state"]
        if state != "active":
            raise ValueError("Game already finished")
        secret = json.loads(row["secret_json"])
        guess_count_before = row["guess_count"]
        exact, partial = _score_feedback(secret, guess)
        new_count = guess_count_before + 1
        conn.execute(
            "INSERT INTO guesses (game_id, guess_index, guess_json, exact, partial) VALUES (?, ?, ?, ?, ?)",
            (game_id, new_count, json.dumps(guess), exact, partial),
        )
        won = exact == CODE_LENGTH
        lost = not won and new_count >= row["max_guesses"]
        if won:
            new_state = "won"
        elif lost:
            new_state = "lost"
        else:
            new_state = "active"
        conn.execute(
            "UPDATE games SET guess_count = ?, state = ? WHERE id = ?",
            (new_count, new_state, game_id),
        )
        conn.commit()
        game_over = new_state != "active"
        return {
            "exact": exact,
            "partial": partial,
            "guess_count": new_count,
            "game_over": game_over,
            "won": won if game_over else False,
        }
    finally:
        conn.close()

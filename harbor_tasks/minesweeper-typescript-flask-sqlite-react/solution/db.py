from __future__ import annotations

import os
import sqlite3

DB_PATH = "/app/data/games.db"

_conn: sqlite3.Connection | None = None


def init_db() -> sqlite3.Connection:
    global _conn
    if _conn is not None:
        return _conn
    os.makedirs("/app/data", exist_ok=True)
    _conn = sqlite3.connect(DB_PATH)
    _conn.execute(
        "CREATE TABLE IF NOT EXISTS games (id TEXT PRIMARY KEY, state TEXT NOT NULL)"
    )
    _conn.commit()
    return _conn


def create_game_record(game_id: str) -> None:
    conn = init_db()
    conn.execute(
        "INSERT OR REPLACE INTO games (id, state) VALUES (?, ?)",
        (game_id, "active"),
    )
    conn.commit()


def update_game_state(game_id: str, state: str) -> None:
    conn = init_db()
    conn.execute("UPDATE games SET state = ? WHERE id = ?", (state, game_id))
    conn.commit()

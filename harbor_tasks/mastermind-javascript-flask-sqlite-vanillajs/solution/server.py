"""Flask API and static UI for Mastermind."""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path

from flask import Flask, jsonify, render_template, request

sys.path.insert(0, "/app")

from game_engine import (  # noqa: E402
    CODE_LENGTH,
    MAX_GUESSES,
    create_game,
    init_db,
    submit_guess,
)

DB_PATH = Path("/app/data/games.db")


def create_app() -> Flask:
    app = Flask(__name__, template_folder="/app/templates", static_folder="/app/static")
    init_db()

    @app.get("/health")
    def health():
        return "", 200

    @app.post("/games")
    def post_games():
        body = request.get_json(silent=True) or {}
        seed = body.get("seed")
        if seed is not None and not isinstance(seed, int):
            return jsonify({"error": "seed must be an integer"}), 400
        g = create_game(seed=seed)
        return (
            jsonify(
                {
                    "gameId": g["id"],
                    "maxGuesses": MAX_GUESSES,
                    "codeLength": CODE_LENGTH,
                }
            ),
            201,
        )

    @app.post("/games/<game_id>/guesses")
    def post_guess(game_id: str):
        body = request.get_json(silent=True)
        if not body or "guess" not in body:
            return jsonify({"error": "missing guess"}), 400
        guess = body["guess"]
        try:
            result = submit_guess(game_id, guess)
        except ValueError as e:
            msg = str(e)
            if "not found" in msg.lower():
                return jsonify({"error": msg}), 404
            if "already finished" in msg.lower():
                return jsonify({"error": msg}), 400
            return jsonify({"error": msg}), 400
        return jsonify(
            {
                "exact": result["exact"],
                "partial": result["partial"],
                "guessCount": result["guess_count"],
                "gameOver": result["game_over"],
                "won": result["won"],
            }
        )

    @app.get("/games/<game_id>")
    def get_game(game_id: str):
        init_db()
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
            if row is None:
                return jsonify({"error": "not found"}), 404
            g_rows = conn.execute(
                "SELECT guess_json, exact, partial FROM guesses WHERE game_id = ? ORDER BY guess_index",
                (game_id,),
            ).fetchall()
            guesses = []
            for gr in g_rows:
                guesses.append(
                    {
                        "guess": json.loads(gr["guess_json"]),
                        "exact": gr["exact"],
                        "partial": gr["partial"],
                    }
                )
            out = {
                "gameId": game_id,
                "state": row["state"],
                "guessCount": row["guess_count"],
                "maxGuesses": row["max_guesses"],
                "guesses": guesses,
                "won": row["state"] == "won",
            }
            if row["state"] in ("won", "lost"):
                out["secret"] = json.loads(row["secret_json"])
            return jsonify(out)
        finally:
            conn.close()

    @app.get("/")
    def index():
        return render_template("index.html")

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, use_reloader=False)

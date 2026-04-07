from __future__ import annotations

import os

from flask import Flask, jsonify, request

from db import create_game_record, init_db, update_game_state
from engine import create_game, get_game, get_visible_board, reveal_cell, toggle_flag

app = Flask(__name__)

init_db()


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/games", methods=["POST"])
def post_games():
    game = create_game()
    create_game_record(game.id)
    return jsonify({"gameId": game.id}), 201


@app.route("/games/<game_id>", methods=["GET"])
def get_game_status(game_id: str):
    game = get_game(game_id)
    if game is None:
        return jsonify({"error": "game not found"}), 404
    state = "won" if game.won else ("lost" if game.lost else "active")
    return jsonify({
        "gameId": game.id,
        "state": state,
        "gameOver": game.game_over,
        "won": game.won,
        "lost": game.lost,
    }), 200


@app.route("/games/<game_id>/board", methods=["GET"])
def get_board(game_id: str):
    game = get_game(game_id)
    if game is None:
        return jsonify({"error": "game not found"}), 404
    return jsonify({"board": get_visible_board(game)}), 200


@app.route("/games/<game_id>/reveal", methods=["POST"])
def post_reveal(game_id: str):
    game = get_game(game_id)
    if game is None:
        return jsonify({"error": "game not found"}), 404

    data = request.get_json(silent=True) or {}
    row = data.get("row")
    col = data.get("col")
    if not isinstance(row, int) or not isinstance(col, int):
        return jsonify({"error": "invalid input"}), 400

    try:
        reveal_cell(game, row, col)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if game.game_over:
        update_game_state(game.id, "won" if game.won else "lost")

    return jsonify({
        "board": get_visible_board(game),
        "gameOver": game.game_over,
        "won": game.won,
        "lost": game.lost,
    }), 200


@app.route("/games/<game_id>/flag", methods=["POST"])
def post_flag(game_id: str):
    game = get_game(game_id)
    if game is None:
        return jsonify({"error": "game not found"}), 404

    data = request.get_json(silent=True) or {}
    row = data.get("row")
    col = data.get("col")
    if not isinstance(row, int) or not isinstance(col, int):
        return jsonify({"error": "invalid input"}), 400

    try:
        toggle_flag(game, row, col)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"board": get_visible_board(game)}), 200


@app.errorhandler(404)
def not_found(_e):
    return jsonify({"error": "Not found"}), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)

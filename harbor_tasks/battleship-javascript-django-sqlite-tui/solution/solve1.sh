#!/usr/bin/env bash
# Milestone 1: Game engine, SQLite persistence, Django API.

set -euo pipefail
mkdir -p /app /app/data /app/output

cat > /app/game_engine.py << 'ENGINE'
"""In-memory Battleship game engine. See /app/engine-contract.md."""

import secrets
from threading import RLock

SIZE = 10
FLEET = [5, 4, 3, 3, 2]

_games = {}
_lock = RLock()


def _new_id() -> str:
    return "g_" + secrets.token_hex(8)


def create_game():
    with _lock:
        gid = _new_id()
        _games[gid] = {
            "id": gid,
            "boards": {},
            "ships": {},
            "sides": [],
            "current_turn": None,
            "shots": [],
            "game_over": False,
            "winner": None,
        }
        return {"id": gid}


def _get(gid):
    g = _games.get(gid)
    if g is None:
        raise ValueError("Game not found")
    return g


def current_turn(gid):
    with _lock:
        return _get(gid)["current_turn"]


def _cells(row, col, length, orientation):
    out = []
    for i in range(length):
        if orientation == "horizontal":
            out.append((row, col + i))
        else:
            out.append((row + i, col))
    return out


def _in_bounds(r, c):
    return 0 <= r < SIZE and 0 <= c < SIZE


def place_ships(gid, player_id, placements):
    with _lock:
        g = _get(gid)
        if not isinstance(placements, list) or len(placements) != len(FLEET):
            raise ValueError("Invalid fleet")
        expected = sorted(FLEET, reverse=True)
        got = sorted([p["length"] for p in placements], reverse=True)
        if got != expected:
            raise ValueError("Invalid fleet lengths")

        board = [[0] * SIZE for _ in range(SIZE)]
        ship_cells_list = []
        for idx, p in enumerate(placements):
            row, col, length = p["row"], p["col"], p["length"]
            orientation = p.get("orientation", "horizontal")
            if orientation not in ("horizontal", "vertical"):
                raise ValueError("Invalid orientation")
            cells = _cells(row, col, length, orientation)
            for r, c in cells:
                if not _in_bounds(r, c):
                    raise ValueError("Out of bounds")
                if board[r][c] != 0:
                    raise ValueError("Overlap")
                board[r][c] = idx + 1
            ship_cells_list.append(cells)

        for ship in ship_cells_list:
            ship_set = set(ship)
            for r, c in ship:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if not _in_bounds(nr, nc):
                            continue
                        if board[nr][nc] == 0:
                            continue
                        if (nr, nc) not in ship_set:
                            raise ValueError("Ships cannot touch")

        if player_id not in g["sides"]:
            if len(g["sides"]) >= 2:
                raise ValueError("Game full")
            g["sides"].append(player_id)
            if len(g["sides"]) == 2:
                g["current_turn"] = g["sides"][0]
        g["boards"][player_id] = board
        g["ships"][player_id] = ship_cells_list


def fire_shot(gid, row, col):
    with _lock:
        g = _get(gid)
        if g["game_over"]:
            raise ValueError("Game already finished")
        if not _in_bounds(row, col):
            raise ValueError("Out of bounds")
        if g["current_turn"] is None or len(g["sides"]) != 2:
            raise ValueError("Both players must place ships before shooting")
        shooter = g["current_turn"]
        target = g["sides"][1] if shooter == g["sides"][0] else g["sides"][0]
        target_board = g["boards"].get(target)
        if target_board is None:
            raise ValueError("Both players must place ships before shooting")
        if target_board[row][col] < 0:
            raise ValueError("Cell already shot")

        result = "miss"
        value = target_board[row][col]
        if value > 0:
            target_board[row][col] = -value
            ship = g["ships"][target][value - 1]
            sunk = all(target_board[r][c] < 0 for r, c in ship)
            result = "sink" if sunk else "hit"
            no_ships_left = all(
                all(target_board[r][c] < 0 for r, c in s)
                for s in g["ships"][target]
            )
            if no_ships_left:
                g["game_over"] = True
                g["winner"] = shooter
        else:
            target_board[row][col] = -999

        g["shots"].append({"shooter": shooter, "row": row, "col": col, "result": result})
        g["current_turn"] = target
        return {"result": result, "game_over": g["game_over"], "winner": g["winner"]}
ENGINE

cat > /app/db.py << 'DBPY'
"""SQLite persistence layer using Python sqlite3."""

import os
import sqlite3
from threading import Lock

DATA_DIR = "/app/data"
DB_PATH = "/app/data/games.db"

_lock = Lock()


def _connect():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=5.0, isolation_level=None)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _lock:
        conn = _connect()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS players (
                  id TEXT PRIMARY KEY,
                  name TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS games (
                  id TEXT PRIMARY KEY,
                  player1_id TEXT NOT NULL,
                  player2_id TEXT,
                  state TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS shots (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  game_id TEXT NOT NULL,
                  shooter_id TEXT NOT NULL,
                  row INTEGER NOT NULL,
                  col INTEGER NOT NULL,
                  result TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS scores (
                  player_id TEXT PRIMARY KEY,
                  wins INTEGER NOT NULL DEFAULT 0,
                  total_games INTEGER NOT NULL DEFAULT 0
                );
                """
            )
        finally:
            conn.close()


def insert_player(player_id, name):
    conn = _connect()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)",
            (player_id, name),
        )
    finally:
        conn.close()


def create_game_record(game_id, player1_id):
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, NULL, 'waiting')",
            (game_id, player1_id),
        )
    finally:
        conn.close()


def join_game_record(game_id, player2_id):
    conn = _connect()
    try:
        conn.execute(
            "UPDATE games SET player2_id = ?, state = 'active' WHERE id = ?",
            (player2_id, game_id),
        )
    finally:
        conn.close()


def get_game_record(game_id):
    conn = _connect()
    try:
        row = conn.execute(
            "SELECT id, player1_id, player2_id, state FROM games WHERE id = ?",
            (game_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "player1_id": row["player1_id"],
            "player2_id": row["player2_id"],
            "state": row["state"],
        }
    finally:
        conn.close()


def record_shot(game_id, shooter_id, row, col, result):
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)",
            (game_id, shooter_id, row, col, result),
        )
    finally:
        conn.close()


def get_history(game_id):
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC",
            (game_id,),
        ).fetchall()
        return [
            {
                "shooterId": r["shooter_id"],
                "row": r["row"],
                "col": r["col"],
                "result": r["result"],
            }
            for r in rows
        ]
    finally:
        conn.close()


def mark_finished(game_id):
    conn = _connect()
    try:
        conn.execute("UPDATE games SET state = 'finished' WHERE id = ?", (game_id,))
    finally:
        conn.close()


def update_scores(winner_id, loser_id):
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1) "
            "ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1",
            (winner_id,),
        )
        conn.execute(
            "INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1) "
            "ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1",
            (loser_id,),
        )
    finally:
        conn.close()


def get_scores():
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT p.id, p.name, COALESCE(s.wins, 0) as wins, COALESCE(s.total_games, 0) as total_games "
            "FROM players p LEFT JOIN scores s ON s.player_id = p.id ORDER BY p.id ASC"
        ).fetchall()
        return [
            {
                "playerId": r["id"],
                "name": r["name"],
                "wins": r["wins"],
                "totalGames": r["total_games"],
            }
            for r in rows
        ]
    finally:
        conn.close()
DBPY

cat > /app/server.py << 'SERVER'
"""Django server entry point. Run as `python server.py` (binds 0.0.0.0:PORT, default 5000)."""

import json
import os
import secrets
import sys

import django
from django.conf import settings


def _configure_django():
    if settings.configured:
        return
    settings.configure(
        DEBUG=False,
        SECRET_KEY=secrets.token_hex(32),
        ALLOWED_HOSTS=["*"],
        ROOT_URLCONF=__name__,
        MIDDLEWARE=[],
        INSTALLED_APPS=[],
        DATABASES={},
        DEFAULT_AUTO_FIELD="django.db.models.BigAutoField",
        LOGGING_CONFIG=None,
    )
    django.setup()


_configure_django()

from django.http import JsonResponse  # noqa: E402
from django.urls import path, re_path  # noqa: E402
from django.views.decorators.csrf import csrf_exempt  # noqa: E402

import db  # noqa: E402
from game_engine import (  # noqa: E402
    create_game,
    current_turn,
    fire_shot,
    place_ships,
)


def _json(status, body):
    return JsonResponse(body, status=status, json_dumps_params={"separators": (",", ":")})


def _err(status, msg):
    return _json(status, {"error": msg})


def _player_id():
    return "pl_" + secrets.token_hex(8)


def _side_for_player(record, player_id):
    if not record:
        return None
    if record["player1_id"] == player_id:
        return "p1"
    if record["player2_id"] == player_id:
        return "p2"
    return None


def _side_to_player(record, side):
    if side == "p1":
        return record["player1_id"]
    return record["player2_id"]


def _parse_body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except Exception:
        return None


@csrf_exempt
def health_view(request):
    return _json(200, {"status": "ok"})


@csrf_exempt
def register_view(request):
    if request.method != "POST":
        return _err(405, "Method not allowed")
    body = _parse_body(request)
    if body is None:
        return _err(400, "Invalid JSON")
    name = body.get("name") or "Player"
    pid = _player_id()
    db.insert_player(pid, name)
    return _json(201, {"playerId": pid, "name": name})


@csrf_exempt
def games_create_view(request):
    if request.method != "POST":
        return _err(405, "Method not allowed")
    body = _parse_body(request)
    if body is None:
        return _err(400, "Invalid JSON")
    player_id = body.get("playerId")
    if not player_id:
        return _err(400, "playerId required")
    db.insert_player(player_id, player_id)
    g = create_game()
    db.create_game_record(g["id"], player_id)
    return _json(201, {"gameId": g["id"], "playerId": player_id, "status": "waiting"})


@csrf_exempt
def games_join_view(request, game_id):
    if request.method != "POST":
        return _err(405, "Method not allowed")
    body = _parse_body(request)
    if body is None:
        return _err(400, "Invalid JSON")
    player_id = body.get("playerId")
    if not player_id:
        return _err(400, "playerId required")
    record = db.get_game_record(game_id)
    if not record:
        return _err(404, "Game not found")
    if record["player2_id"]:
        return _err(400, "Game full")
    db.insert_player(player_id, player_id)
    db.join_game_record(game_id, player_id)
    return _json(200, {"gameId": game_id, "status": "active"})


@csrf_exempt
def games_place_view(request, game_id):
    if request.method != "POST":
        return _err(405, "Method not allowed")
    body = _parse_body(request)
    if body is None:
        return _err(400, "Invalid JSON")
    player_id = body.get("playerId")
    ships = body.get("ships")
    if not player_id or ships is None:
        return _err(400, "playerId and ships required")
    record = db.get_game_record(game_id)
    side = _side_for_player(record, player_id)
    if not record or not side:
        return _err(404, "Game or player not found")
    try:
        place_ships(game_id, side, ships)
    except Exception as e:
        return _err(400, str(e))
    return _json(200, {"ok": True})


@csrf_exempt
def games_shots_view(request, game_id):
    if request.method != "POST":
        return _err(405, "Method not allowed")
    body = _parse_body(request)
    if body is None:
        return _err(400, "Invalid JSON")
    player_id = body.get("playerId")
    row = body.get("row")
    col = body.get("col")
    if player_id is None or row is None or col is None:
        return _err(400, "playerId, row, col required")
    record = db.get_game_record(game_id)
    side = _side_for_player(record, player_id)
    if not record or not side:
        return _err(404, "Game or player not found")
    try:
        if current_turn(game_id) != side:
            return _err(400, "Not your turn")
        sr = fire_shot(game_id, int(row), int(col))
    except Exception as e:
        return _err(400, str(e))
    db.record_shot(game_id, player_id, int(row), int(col), sr["result"])
    winner_player_id = None
    if sr["game_over"] and sr["winner"]:
        winner_player_id = _side_to_player(record, sr["winner"])
        loser_side = "p2" if sr["winner"] == "p1" else "p1"
        loser_player_id = _side_to_player(record, loser_side)
        if winner_player_id and loser_player_id:
            db.update_scores(winner_player_id, loser_player_id)
        db.mark_finished(game_id)
    return _json(200, {
        "result": sr["result"],
        "gameOver": bool(sr["game_over"]),
        "winner": winner_player_id,
    })


@csrf_exempt
def games_get_view(request, game_id):
    record = db.get_game_record(game_id)
    if not record:
        return _err(404, "Game not found")
    return _json(200, {
        "gameId": record["id"],
        "status": record["state"],
        "player1Id": record["player1_id"],
        "player2Id": record["player2_id"],
    })


@csrf_exempt
def games_history_view(request, game_id):
    record = db.get_game_record(game_id)
    if not record:
        return _err(404, "Game not found")
    return _json(200, {"gameId": game_id, "history": db.get_history(game_id)})


@csrf_exempt
def scores_view(request):
    return _json(200, {"scores": db.get_scores()})


@csrf_exempt
def not_found_view(request, *args, **kwargs):
    return _err(404, "Not found")


urlpatterns = [
    path("health", health_view),
    path("health/", health_view),
    path("register", register_view),
    path("register/", register_view),
    path("games", games_create_view),
    path("games/", games_create_view),
    path("scores", scores_view),
    path("scores/", scores_view),
    path("games/<str:game_id>/join", games_join_view),
    path("games/<str:game_id>/join/", games_join_view),
    path("games/<str:game_id>/place", games_place_view),
    path("games/<str:game_id>/place/", games_place_view),
    path("games/<str:game_id>/shots", games_shots_view),
    path("games/<str:game_id>/shots/", games_shots_view),
    path("games/<str:game_id>/history", games_history_view),
    path("games/<str:game_id>/history/", games_history_view),
    path("games/<str:game_id>", games_get_view),
    path("games/<str:game_id>/", games_get_view),
    re_path(r"^.*$", not_found_view),
]


def main():
    db.init_db()
    port = os.environ.get("PORT", "5000")
    from django.core.management import execute_from_command_line
    execute_from_command_line([
        sys.argv[0],
        "runserver",
        f"0.0.0.0:{port}",
        "--noreload",
        "--skip-checks",
    ])


if __name__ == "__main__":
    main()
SERVER

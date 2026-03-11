#!/usr/bin/env python3
"""Deterministic Battleship Flask API used by task verifier."""

from __future__ import annotations

import argparse
import atexit
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

from flask import Flask, jsonify, request

BOARD_SIZE = 10
FLEET = [5, 4, 3, 3, 2]
UNKNOWN = "?"
HIT = "X"
MISS = "."

app = Flask(__name__)


@dataclass
class ShipState:
    length: int
    cells: set[tuple[int, int]]
    hits: set[tuple[int, int]]

    @property
    def sunk(self) -> bool:
        return self.cells == self.hits


class GameState:
    def __init__(self, game_id: str, seed: int) -> None:
        self.game_id = game_id
        self.seed = seed
        self.status = "initialized"
        self.enemy_ships: list[ShipState] = _generate_enemy_ships(seed)
        self.player_ships: list[dict[str, Any]] = []
        self.shots_fired: list[tuple[int, int]] = []
        self.shot_set: set[tuple[int, int]] = set()
        self.known_board = [[UNKNOWN for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.hit_cells: set[tuple[int, int]] = set()
        self.sunk_count = 0

    def to_status(self) -> dict[str, Any]:
        return {
            "gameId": self.game_id,
            "status": self.status,
            "moves": len(self.shots_fired),
            "hits": len(self.hit_cells),
            "sunkShips": self.sunk_count,
            "knownBoard": self.known_board,
        }


GAMES: dict[str, GameState] = {}
CALL_LOG_PATH: Path | None = None
CALL_METRICS: dict[str, Any] = {
    "total_calls": 0,
    "by_endpoint": {},
    "init_calls": 0,
    "place_calls": 0,
    "status_calls": 0,
    "attack_calls": 0,
    "attacks_per_game": {},
}


def _record_call(endpoint: str, game_id: str | None = None) -> None:
    CALL_METRICS["total_calls"] += 1
    CALL_METRICS["by_endpoint"][endpoint] = CALL_METRICS["by_endpoint"].get(endpoint, 0) + 1
    if endpoint == "init":
        CALL_METRICS["init_calls"] += 1
    elif endpoint == "place-ships":
        CALL_METRICS["place_calls"] += 1
    elif endpoint == "status":
        CALL_METRICS["status_calls"] += 1
    elif endpoint == "attack":
        CALL_METRICS["attack_calls"] += 1
        if game_id:
            per_game = CALL_METRICS["attacks_per_game"]
            per_game[game_id] = per_game.get(game_id, 0) + 1


def _flush_metrics() -> None:
    if CALL_LOG_PATH is None:
        return
    CALL_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CALL_LOG_PATH.write_text(json.dumps(CALL_METRICS, indent=2), encoding="utf-8")


def _in_bounds(row: int, col: int) -> bool:
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


def _expand_neighbors(cell: tuple[int, int]) -> set[tuple[int, int]]:
    row, col = cell
    out: set[tuple[int, int]] = set()
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            nr = row + dr
            nc = col + dc
            if _in_bounds(nr, nc):
                out.add((nr, nc))
    return out


def _ship_cells(row: int, col: int, length: int, orientation: str) -> list[tuple[int, int]]:
    if orientation == "horizontal":
        return [(row, col + i) for i in range(length)]
    if orientation == "vertical":
        return [(row + i, col) for i in range(length)]
    raise ValueError("orientation must be 'horizontal' or 'vertical'")


def _validate_player_ships(ships: Any) -> tuple[bool, str]:
    if not isinstance(ships, list):
        return False, "ships must be a list"
    if len(ships) != len(FLEET):
        return False, "ships must contain exactly 5 entries"

    lengths = sorted([ship.get("length") for ship in ships if isinstance(ship, dict)])
    if lengths != sorted(FLEET):
        return False, "ships must have lengths [5,4,3,3,2]"

    occupied: set[tuple[int, int]] = set()
    blocked: set[tuple[int, int]] = set()

    for ship in ships:
        if not isinstance(ship, dict):
            return False, "each ship must be an object"
        for key in ("row", "col", "length", "orientation"):
            if key not in ship:
                return False, f"missing key '{key}' in ship"
        row = ship["row"]
        col = ship["col"]
        length = ship["length"]
        orientation = ship["orientation"]

        if not isinstance(row, int) or not isinstance(col, int) or not isinstance(length, int):
            return False, "row, col, and length must be integers"
        if orientation not in {"horizontal", "vertical"}:
            return False, "orientation must be 'horizontal' or 'vertical'"

        try:
            cells = _ship_cells(row, col, length, orientation)
        except ValueError as exc:
            return False, str(exc)

        if any(not _in_bounds(r, c) for r, c in cells):
            return False, "ship placement out of bounds"
        if any(cell in occupied for cell in cells):
            return False, "ships overlap"
        if any(cell in blocked for cell in cells):
            return False, "ships may not touch, including diagonals"

        for cell in cells:
            occupied.add(cell)
        for cell in cells:
            blocked.update(_expand_neighbors(cell))

    return True, ""


def _generate_enemy_ships(seed: int) -> list[ShipState]:
    rng = random.Random(seed)
    occupied: set[tuple[int, int]] = set()
    blocked: set[tuple[int, int]] = set()
    ships: list[ShipState] = []

    for length in FLEET:
        placed = False
        for _ in range(10_000):
            orientation = rng.choice(["horizontal", "vertical"])
            if orientation == "horizontal":
                row = rng.randrange(0, BOARD_SIZE)
                col = rng.randrange(0, BOARD_SIZE - length + 1)
            else:
                row = rng.randrange(0, BOARD_SIZE - length + 1)
                col = rng.randrange(0, BOARD_SIZE)

            cells = set(_ship_cells(row, col, length, orientation))
            if cells & occupied:
                continue
            if cells & blocked:
                continue

            occupied.update(cells)
            for cell in cells:
                blocked.update(_expand_neighbors(cell))
            ships.append(ShipState(length=length, cells=cells, hits=set()))
            placed = True
            break
        if not placed:
            raise RuntimeError("failed to place fleet deterministically")

    return ships


@app.post("/game/init")
def init_game():
    _record_call("init")
    payload = request.get_json(silent=True) or {}
    seed = payload.get("seed", 0)
    if not isinstance(seed, int):
        return jsonify({"error": "seed must be an integer"}), 400

    game_id = f"g-{uuid4().hex[:12]}"
    GAMES[game_id] = GameState(game_id=game_id, seed=seed)
    return jsonify(
        {
            "gameId": game_id,
            "boardSize": BOARD_SIZE,
            "fleet": FLEET,
            "status": "initialized",
        }
    )


@app.post("/game/place-ships")
def place_ships():
    payload = request.get_json(silent=True) or {}
    game_id = payload.get("gameId")
    _record_call("place-ships", game_id=game_id if isinstance(game_id, str) else None)

    if not isinstance(game_id, str):
        return jsonify({"error": "gameId is required"}), 400
    if game_id not in GAMES:
        return jsonify({"error": "unknown gameId"}), 404

    game = GAMES[game_id]
    if game.status not in {"initialized", "ready"}:
        return jsonify({"error": "cannot place ships after game completion"}), 400

    ships = payload.get("ships")
    ok, message = _validate_player_ships(ships)
    if not ok:
        return jsonify({"error": message}), 400

    game.player_ships = ships
    game.status = "ready"
    return jsonify({"ok": True, "status": game.status})


@app.post("/game/attack")
def attack():
    payload = request.get_json(silent=True) or {}
    game_id = payload.get("gameId")
    _record_call("attack", game_id=game_id if isinstance(game_id, str) else None)

    if not isinstance(game_id, str):
        return jsonify({"error": "gameId is required"}), 400
    if game_id not in GAMES:
        return jsonify({"error": "unknown gameId"}), 404

    game = GAMES[game_id]
    if game.status == "initialized":
        return jsonify({"error": "place ships before attacking"}), 400
    if game.status == "won":
        return jsonify({"error": "game already finished"}), 400

    row = payload.get("row")
    col = payload.get("col")
    if not isinstance(row, int) or not isinstance(col, int):
        return jsonify({"error": "row and col must be integers"}), 400
    if not _in_bounds(row, col):
        return jsonify({"error": "coordinates out of bounds"}), 400

    shot = (row, col)
    if shot in game.shot_set:
        return jsonify(
            {
                "result": "already",
                "gameOver": False,
                "moves": len(game.shots_fired),
                "hits": len(game.hit_cells),
                "sunkShips": game.sunk_count,
            }
        )

    game.shot_set.add(shot)
    game.shots_fired.append(shot)

    hit_ship: ShipState | None = None
    for ship in game.enemy_ships:
        if shot in ship.cells:
            ship.hits.add(shot)
            game.hit_cells.add(shot)
            hit_ship = ship
            break

    if hit_ship is None:
        game.known_board[row][col] = MISS
        return jsonify(
            {
                "result": "miss",
                "gameOver": False,
                "moves": len(game.shots_fired),
                "hits": len(game.hit_cells),
                "sunkShips": game.sunk_count,
            }
        )

    game.known_board[row][col] = HIT

    if all(ship.sunk for ship in game.enemy_ships):
        game.sunk_count = len(game.enemy_ships)
        game.status = "won"
        return jsonify(
            {
                "result": "won",
                "gameOver": True,
                "moves": len(game.shots_fired),
                "hits": len(game.hit_cells),
                "sunkShips": game.sunk_count,
            }
        )

    if hit_ship.sunk:
        game.sunk_count = sum(1 for ship in game.enemy_ships if ship.sunk)
        return jsonify(
            {
                "result": "sunk",
                "gameOver": False,
                "sunkShipLength": hit_ship.length,
                "moves": len(game.shots_fired),
                "hits": len(game.hit_cells),
                "sunkShips": game.sunk_count,
            }
        )

    return jsonify(
        {
            "result": "hit",
            "gameOver": False,
            "moves": len(game.shots_fired),
            "hits": len(game.hit_cells),
            "sunkShips": game.sunk_count,
        }
    )


@app.get("/game/status")
def status():
    game_id = request.args.get("gameId")
    _record_call("status", game_id=game_id if isinstance(game_id, str) else None)
    if not game_id:
        return jsonify({"error": "gameId query param is required"}), 400
    if game_id not in GAMES:
        return jsonify({"error": "unknown gameId"}), 404
    game = GAMES[game_id]
    return jsonify(game.to_status())


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Battleship Flask API server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=5000, type=int)
    parser.add_argument("--calls-log", default="", help="Optional path to write API call metrics JSON")
    return parser.parse_args()


def main() -> None:
    global CALL_LOG_PATH

    args = _parse_args()
    if args.calls_log:
        CALL_LOG_PATH = Path(args.calls_log)
        atexit.register(_flush_metrics)

    app.run(host=args.host, port=args.port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()

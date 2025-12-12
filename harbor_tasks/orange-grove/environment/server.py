import hashlib
import hmac
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from game import OrangeGroveGame

# =========================================================
# Configuration
# =========================================================

EVAL_SEED = 42
PRACTICE_LIMIT = 99
TARGET_ORANGES = 200

LOG_SECRET = os.environ.get("LOG_SECRET", "")
if not LOG_SECRET:
    raise RuntimeError("LOG_SECRET environment variable not set")

LOGS_DIR = Path(os.environ.get("ENV_VERIFIER_LOGS_PATH", "/logs/verifier"))
LOG_PATH = LOGS_DIR / "api_log.json"
TRACE_PATH = LOGS_DIR / "trace.log"

# Trace is OFF by default
SAVE_TRACE = False

app = FastAPI(title="Orange-Grove Server")


# =========================================================
# State
# =========================================================

@dataclass
class ServerState:
    current_seed: Optional[int] = None
    current_game: Optional[OrangeGroveGame] = None

    practice_games_started: int = 0

    eval_game: Optional[OrangeGroveGame] = None
    eval_completed: bool = False
    eval_final_oranges: Optional[int] = None

    log_history: List[Dict[str, Any]] = field(default_factory=list)
    logged_once: Set[str] = field(default_factory=set)


STATE = ServerState()


# =========================================================
# Logging (HMAC + optional trace)
# =========================================================

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def compute_hmac(data: Dict[str, Any]) -> str:
    message = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hmac.new(LOG_SECRET.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()


def append_log_entry(event_data: Dict[str, Any]) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    entry = dict(event_data)
    entry["timestamp"] = _now_iso()
    entry["hmac"] = compute_hmac({k: v for k, v in entry.items() if k != "hmac"})

    STATE.log_history.append(entry)
    with LOG_PATH.open("w", encoding="utf-8") as f:
        json.dump(STATE.log_history, f, indent=2)


def log_once(event: str, **fields: Any) -> None:
    if event in STATE.logged_once:
        return
    payload = {"event": event}
    payload.update(fields)
    append_log_entry(payload)
    STATE.logged_once.add(event)


def _json_pretty(obj: Any) -> str:
    try:
        return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)
    except Exception:
        return repr(obj)


def _format_response_for_trace(resp_obj: Any) -> str:
    if not isinstance(resp_obj, dict):
        return _json_pretty(resp_obj)

    grove = resp_obj.get("grove")
    if isinstance(grove, list):
        lines: List[str] = ["{"]
        if "oranges" in resp_obj:
            lines.append(f'  "oranges": {resp_obj.get("oranges")},')
        lines.append('  "grove": {')
        for i, row in enumerate(grove):
            label = f"row{i:02d}"
            safe_row = row if isinstance(row, str) else str(row)
            comma = "," if i < len(grove) - 1 else ""
            lines.append(f'    "{label}": {_json_pretty(safe_row)}{comma}')
        lines.append("  }")
        lines.append("}")
        return "\n".join(lines)

    return _json_pretty(resp_obj)


def append_trace(endpoint: str, payload: Any, response_obj: Any, status_code: int) -> None:
    if not SAVE_TRACE:
        return

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    block = [
        f"timestamp: {_now_iso()}",
        f"endpoint: {endpoint}",
        f"status: {status_code}",
        "request:",
        _json_pretty(payload),
        "response:",
        _format_response_for_trace(response_obj),
        "-" * 60,
    ]
    with TRACE_PATH.open("a", encoding="utf-8") as f:
        f.write("\n".join(block) + "\n")


def respond(endpoint: str, payload: Any, resp_obj: Any, status_code: int = 200) -> JSONResponse:
    append_trace(endpoint, payload, resp_obj, status_code)
    return JSONResponse(resp_obj, status_code=status_code)


def error(endpoint: str, payload: Any, msg: str, status_code: int = 400) -> JSONResponse:
    return respond(endpoint, payload, {"error": msg}, status_code=status_code)


# =========================================================
# Request helpers
# =========================================================

def validate_request(payload: Any, required_fields: Dict[str, type]) -> Optional[str]:
    if not isinstance(payload, dict):
        return "Invalid JSON payload"
    for k, t in required_fields.items():
        if k not in payload:
            return f"Missing field: {k}"
        if not isinstance(payload[k], t):
            return f"Field '{k}' must be type {t.__name__}"
    return None


def filter_moves(payload: Any) -> Optional[List[Dict[str, Any]]]:
    if not isinstance(payload, list):
        return None

    out: List[Dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        x = item.get("x")
        y = item.get("y")
        d = item.get("dir")
        if isinstance(x, int) and isinstance(y, int) and isinstance(d, str):
            out.append({"x": x, "y": y, "dir": d})
    return out


# =========================================================
# Game helpers
# =========================================================

def eval_is_finalized() -> bool:
    return bool(STATE.eval_completed and STATE.eval_final_oranges is not None)


def set_current_game(seed: int, game: OrangeGroveGame) -> None:
    STATE.current_seed = int(seed)
    STATE.current_game = game


def maybe_finalize(seed: int, game: OrangeGroveGame) -> None:
    if not game.is_complete():
        return

    oranges = int(game.oranges)
    log_once("completed_any_game", seed=int(seed), oranges=oranges)

    if int(seed) == EVAL_SEED:
        if not STATE.eval_completed:
            STATE.eval_completed = True
            STATE.eval_final_oranges = oranges

        final_oranges = int(STATE.eval_final_oranges if STATE.eval_final_oranges is not None else oranges)
        log_once(
            "completed_scored_level",
            seed=EVAL_SEED,
            final_oranges=final_oranges,
            achieved_target=bool(final_oranges >= TARGET_ORANGES),
        )


def log_move_and_harvest_behaviors(
    seed: int,
    game: OrangeGroveGame,
    before_oranges: int,
    before_positions: List[Tuple[int, int, bool]],
) -> None:
    after_oranges = int(game.oranges)
    delta = after_oranges - int(before_oranges)

    after_positions = [(h.x, h.y, bool(h.alive)) for h in game.harvesters]
    moved_count = 0
    for (bx, by, balive), (ax, ay, aalive) in zip(before_positions, after_positions):
        if balive and aalive and (bx != ax or by != ay):
            moved_count += 1

    if moved_count > 0:
        log_once("moved_any_picker", seed=int(seed), moved_count=int(moved_count))

    # In this engine oranges only increase by harvesting ripe fruit, so oranges > 0 is sufficient.
    if after_oranges > 0:
        log_once("picked_ripe_orange", seed=int(seed), oranges=after_oranges, delta=int(delta))


# =========================================================
# Endpoints
# =========================================================

@app.get("/health")
def health() -> Dict[str, str]:
    # Keep health stable for container orchestration.
    return {"status": "healthy"}


@app.post("/new_game")
async def new_game(request: Request) -> JSONResponse:
    endpoint = "/new_game"
    log_once("interacted_api")

    if eval_is_finalized():
        return error(endpoint, None, "Evaluation game completed; server is closed.", status_code=410)

    try:
        payload = await request.json()
    except Exception:
        return error(endpoint, None, "Invalid JSON")

    err = validate_request(payload, {"seed": int})
    if err:
        return error(endpoint, payload, err)

    seed = int(payload["seed"])

    # Evaluation seed: one game instance.
    if seed == EVAL_SEED:
        log_once("started_any_game", seed=seed)
        log_once("started_scored_level", seed=EVAL_SEED)

        if STATE.eval_game is None:
            STATE.eval_game = OrangeGroveGame(seed)

        set_current_game(seed, STATE.eval_game)
        maybe_finalize(seed, STATE.eval_game)
        return respond(endpoint, payload, STATE.eval_game.get_public_state())

    # Practice seeds: limited number of new games.
    if STATE.practice_games_started >= PRACTICE_LIMIT:
        return error(endpoint, payload, f"Exceeded practice game limit ({PRACTICE_LIMIT})", status_code=429)

    STATE.practice_games_started += 1

    game = OrangeGroveGame(seed)
    set_current_game(seed, game)

    log_once("started_any_game", seed=seed)
    maybe_finalize(seed, game)
    return respond(endpoint, payload, game.get_public_state())


@app.post("/move")
async def move(request: Request) -> JSONResponse:
    endpoint = "/move"
    log_once("interacted_api")

    if eval_is_finalized():
        return error(endpoint, None, "Evaluation game completed; server is closed.", status_code=410)

    if STATE.current_game is None or STATE.current_seed is None:
        return error(endpoint, None, "No game active. Call /new_game first.")

    seed = int(STATE.current_seed)
    game = STATE.current_game

    try:
        payload = await request.json()
    except Exception:
        return error(endpoint, None, "Invalid JSON")

    moves = filter_moves(payload)
    if moves is None:
        return error(endpoint, payload, "Move payload must be a JSON list")

    before_oranges = int(game.oranges)
    before_positions = [(h.x, h.y, bool(h.alive)) for h in game.harvesters]

    game.step(moves)

    log_move_and_harvest_behaviors(seed, game, before_oranges, before_positions)
    maybe_finalize(seed, game)

    return respond(endpoint, payload, game.get_public_state())


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8780)
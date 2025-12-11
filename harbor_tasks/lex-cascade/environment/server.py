# harbor_tasks/lex-cascade/environment/server.py

"""Lex-Cascade Game Server - orchestrates game loop between sandbox and engine."""

import os
from typing import Optional

import requests
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from game import LexCascadeSimulator, load_wordlist

SANDBOX_URL = os.environ.get("SANDBOX_URL", "http://lex-sandbox:8781")

# Latency constraint per instructions: under ~3 ms on average.
MAX_LATENCY_MS = 3.0

app = FastAPI(title="Lex-Cascade Server")

# Stores the last successfully submitted code for seed 0
last_submission_code: Optional[str] = None


class RunRequest(BaseModel):
    # If code is None, use the last stored seed-0 submission
    code: Optional[str] = None
    seed: int


def run_game(code: str, seed: int, wordlist: list[str]) -> dict:
    """Load code into sandbox, run one game, and return validity/completion/score/latency."""
    valid = True
    completed = False
    total_latency = 0.0
    num_calls = 0

    # Load the agent into the sandbox, passing wordlist once at init
    resp = requests.post(f"{SANDBOX_URL}/load", json={"code": code, "wordlist": wordlist}, timeout=30)
    if resp.status_code != 200:
        # Sandbox rejected the agent (syntax error, missing class, etc.)
        valid = False
        return {
            "valid": valid,
            "completed": completed,
            "score": 0,
            "avg_latency_ms": 0.0,
        }

    sim = LexCascadeSimulator(wordlist, seed)

    while not sim.game_over:
        board_view, next_letter = sim.get_state()
        clears = sim.clears_remaining

        resp = requests.post(
            f"{SANDBOX_URL}/play_turn",
            json={
                "board": board_view,
                "next_letter": next_letter,
                "clears_remaining": clears,
            },
            timeout=10,
        )

        if resp.status_code != 200:
            # Agent crashed or misbehaved during a turn
            valid = False
            completed = False
            break

        try:
            result = resp.json()
        except Exception:
            valid = False
            completed = False
            break

        latency_ms = float(result.get("latency_ms", 0.0))
        total_latency += latency_ms
        num_calls += 1

        move = result.get("move")
        try:
            sim.apply_move(move)
        except Exception:
            # Invalid move or other simulator error caused by the agent
            valid = False
            completed = False
            break

    if sim.game_over:
        completed = True

    avg_latency = total_latency / max(num_calls, 1)

    return {
        "valid": valid,
        "completed": completed,
        "score": sim.score,
        "avg_latency_ms": avg_latency,
    }


@app.post("/run")
def run_endpoint(req: RunRequest):
    """
    Single public endpoint.

    - If req.code is not None:
        * Run a game with that code and seed.
        * If seed == 0 and the run is valid, store this code as the "last submission".
    - If req.code is None:
        * Run a game using the last stored seed-0 code.
        * If no such code exists, return HTTP 400.
    """
    global last_submission_code

    wordlist = load_wordlist()

    if req.code is None:
        if last_submission_code is None:
            raise HTTPException(400, "No prior valid seed-0 submission found")
        code_to_use = last_submission_code
        is_seed0_submission = False
    else:
        code_to_use = req.code
        is_seed0_submission = (req.seed == 0)

    result = run_game(code_to_use, req.seed, wordlist)

    # If this is a seed-0 run with explicit code and it is valid, save as last submission
    if is_seed0_submission:
        last_submission_code = code_to_use

    return result


@app.get("/health")
def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8780)
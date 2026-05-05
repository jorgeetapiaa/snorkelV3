"""Cargo-route delivery network optimization server."""
import hashlib
import hmac
import json
import os
import random
import time
import uuid
from itertools import combinations

from flask import Flask, jsonify, request

app = Flask(__name__)

MODEL_SECRET = os.environ.get("MODEL_SECRET") or ""
if not MODEL_SECRET:
    raise RuntimeError("MODEL_SECRET must be set to a non-empty value")
LOG_SECRET = os.environ.get("LOG_SECRET") or "cargo_route_l0g_2026"

SEEDS = [29, 67, 103, 149, 191]
NUM_PACKAGES = 8
NUM_ROUTES = 3
TEST_BUDGET = 10
NOISE_AMPLITUDE = 2
NUM_RANDOM_SAMPLES = 2000

event_log = []
games = {}
active_game = {}
started_seeds = set()


def sign_event(event_dict):
    """Sign an event dict with HMAC-SHA256 using LOG_SECRET."""
    msg = json.dumps(
        {k: v for k, v in sorted(event_dict.items()) if k != "sig"},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hmac.new(
        LOG_SECRET.encode(), msg.encode(), hashlib.sha256
    ).hexdigest()[:16]


def log_event(event_type, seed, **kwargs):
    """Create a signed event and append to the log."""
    ev = {
        "type": event_type,
        "seed": seed,
        "ts": time.time(),
        **kwargs,
    }
    ev["sig"] = sign_event(ev)
    event_log.append(ev)
    return ev


def gen_hidden_pairs(seed):
    """Generate 3 bonus pairs and 3 conflict pairs from seed."""
    rng = random.Random(
        hmac.new(
            MODEL_SECRET.encode(),
            f"cargo-route-pairs-{seed}".encode(),
            hashlib.sha256,
        ).hexdigest()
    )
    all_pairs = list(combinations(range(NUM_PACKAGES), 2))
    rng.shuffle(all_pairs)
    bonus_pairs = all_pairs[:3]
    conflict_pairs = all_pairs[3:6]
    return bonus_pairs, conflict_pairs


def gen_package_weights(seed):
    """Generate per-package weights from seed."""
    rng = random.Random(
        hmac.new(
            MODEL_SECRET.encode(),
            f"cargo-route-weights-{seed}".encode(),
            hashlib.sha256,
        ).hexdigest()
    )
    return [round(rng.uniform(3.0, 8.0), 2) for _ in range(NUM_PACKAGES)]


def compute_score(routes, bonus_pairs, conflict_pairs, weights):
    """Compute delivery score for a route assignment."""
    # Count packages per route
    route_counts = [0] * NUM_ROUTES
    for r in routes:
        route_counts[r] += 1

    # Base throughput with congestion penalty
    base_throughput = 0.0
    for i in range(NUM_PACKAGES):
        r = routes[i]
        count = route_counts[r]
        base_throughput += weights[i] * (1 - 0.15 * (count - 1))

    # Bonus pairs: +8 if on same route
    pair_bonus = 0.0
    for i, j in bonus_pairs:
        if routes[i] == routes[j]:
            pair_bonus += 8.0

    # Conflict pairs: -10 if on same route
    pair_conflict = 0.0
    for i, j in conflict_pairs:
        if routes[i] == routes[j]:
            pair_conflict += 10.0

    score = base_throughput + pair_bonus - pair_conflict
    return round(score, 2)


def compute_threshold(seed):
    """Compute the 95th percentile threshold for a seed."""
    bonus_pairs, conflict_pairs = gen_hidden_pairs(seed)
    weights = gen_package_weights(seed)
    rng = random.Random(seed * 9999 + 42)
    scores = []
    for _ in range(NUM_RANDOM_SAMPLES):
        routes = [rng.randint(0, NUM_ROUTES - 1) for _ in range(NUM_PACKAGES)]
        s = compute_score(routes, bonus_pairs, conflict_pairs, weights)
        scores.append(s)
    scores.sort()
    idx = int(len(scores) * 0.95)
    return scores[idx]


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/new_game", methods=["POST"])
def new_game():
    data = request.get_json(force=True)
    seed = data.get("seed")
    if seed not in SEEDS:
        return jsonify({"error": f"Invalid seed. Must be one of {SEEDS}"}), 400
    if seed in started_seeds:
        return jsonify({"error": "game already started for this seed"}), 400
    started_seeds.add(seed)

    game_id = str(uuid.uuid4())[:8]
    threshold = compute_threshold(seed)
    games[game_id] = {
        "seed": seed,
        "test_count": 0,
        "submitted": False,
        "threshold": threshold,
    }
    active_game[seed] = game_id

    log_event("new_game", seed, game_id=game_id)
    return jsonify({
        "game_id": game_id,
        "seed": seed,
        "num_packages": NUM_PACKAGES,
        "num_routes": NUM_ROUTES,
        "test_budget": TEST_BUDGET,
        "threshold": threshold,
        "message": f"Route {NUM_PACKAGES} packages across {NUM_ROUTES} routes. "
                   f"Beat delivery score {threshold}.",
    })


@app.route("/test_route", methods=["POST"])
def test_route():
    data = request.get_json(force=True)
    game_id = data.get("game_id")
    routes = data.get("routes")

    if game_id not in games:
        return jsonify({"error": "Invalid game_id"}), 400

    game = games[game_id]
    if game["submitted"]:
        return jsonify({"error": "Game already submitted"}), 400
    if game["test_count"] >= TEST_BUDGET:
        return jsonify({"error": "Test budget exhausted"}), 400

    if not isinstance(routes, list) or len(routes) != NUM_PACKAGES:
        return jsonify({
            "error": f"routes must be a list of {NUM_PACKAGES} integers"
        }), 400

    for r in routes:
        if not isinstance(r, int) or r < 0 or r >= NUM_ROUTES:
            return jsonify({
                "error": f"Each route must be an integer 0-{NUM_ROUTES - 1}"
            }), 400

    seed = game["seed"]
    bonus_pairs, conflict_pairs = gen_hidden_pairs(seed)
    weights = gen_package_weights(seed)
    true_score = compute_score(routes, bonus_pairs, conflict_pairs, weights)

    rng = random.Random(
        hash((seed, tuple(routes), game["test_count"]))
    )
    noise = rng.uniform(-NOISE_AMPLITUDE, NOISE_AMPLITUDE)
    noisy_score = round(true_score + noise, 2)

    game["test_count"] += 1

    log_event(
        "test_route", seed,
        game_id=game_id,
        routes=routes,
        noisy_score=noisy_score,
        test_number=game["test_count"],
    )

    return jsonify({
        "game_id": game_id,
        "noisy_score": noisy_score,
        "test_number": game["test_count"],
        "tests_remaining": TEST_BUDGET - game["test_count"],
    })


@app.route("/submit", methods=["POST"])
def submit():
    data = request.get_json(force=True)
    game_id = data.get("game_id")
    routes = data.get("routes")

    if game_id not in games:
        return jsonify({"error": "Invalid game_id"}), 400

    game = games[game_id]
    if game["submitted"]:
        return jsonify({"error": "Already submitted"}), 400

    if not isinstance(routes, list) or len(routes) != NUM_PACKAGES:
        return jsonify({
            "error": f"routes must be a list of {NUM_PACKAGES} integers"
        }), 400

    for r in routes:
        if not isinstance(r, int) or r < 0 or r >= NUM_ROUTES:
            return jsonify({
                "error": f"Each route must be an integer 0-{NUM_ROUTES - 1}"
            }), 400

    seed = game["seed"]
    bonus_pairs, conflict_pairs = gen_hidden_pairs(seed)
    weights = gen_package_weights(seed)
    true_score = compute_score(routes, bonus_pairs, conflict_pairs, weights)
    won = true_score >= game["threshold"]
    game["submitted"] = True

    log_event(
        "submit", seed,
        game_id=game_id,
        routes=routes,
        score=true_score,
        threshold=game["threshold"],
        won=won,
    )

    return jsonify({
        "game_id": game_id,
        "score": true_score,
        "threshold": game["threshold"],
        "won": won,
    })


@app.route("/finish", methods=["POST"])
def finish():
    data = request.get_json(force=True)
    game_id = data.get("game_id")

    if game_id not in games:
        return jsonify({"error": "Invalid game_id"}), 400

    game = games[game_id]
    seed = game["seed"]
    won = False
    score = 0.0
    threshold = game["threshold"]

    submit_events = [
        e for e in event_log
        if e["type"] == "submit" and e.get("game_id") == game_id
    ]
    if submit_events:
        last = submit_events[-1]
        won = last["won"]
        score = last["score"]

    log_event(
        "finish", seed,
        game_id=game_id,
        won=won,
        score=score,
        threshold=threshold,
    )

    return jsonify({
        "game_id": game_id,
        "seed": seed,
        "won": won,
        "score": score,
        "threshold": threshold,
    })


@app.route("/export_log", methods=["GET"])
def export_log():
    return jsonify({"events": event_log})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8780)

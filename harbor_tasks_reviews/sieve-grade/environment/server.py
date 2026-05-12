import hashlib
import hmac
import json
import os
import random
import time

from flask import Flask, jsonify, request

app = Flask(__name__)

LOG_SECRET = os.environ["LOG_SECRET"]
MODEL_SECRET = os.environ["MODEL_SECRET"]

games = {}
event_log = []


def sign_event(ev):
    ev_copy = {k: v for k, v in ev.items() if k != "sig"}
    msg = json.dumps(ev_copy, sort_keys=True)
    sig = hmac.HMAC(LOG_SECRET.encode(), msg.encode(), hashlib.sha256).hexdigest()[:16]
    return {**ev_copy, "sig": sig}


def log_event(ev_type, seed, data):
    ev = {"type": ev_type, "seed": seed, "ts": time.time(), **data}
    signed = sign_event(ev)
    event_log.append(signed)
    return signed


def get_params(seed):
    h0 = hmac.HMAC(
        MODEL_SECRET.encode(), f"{seed}:sieve".encode(), hashlib.sha256
    ).digest()
    rng = random.Random(int.from_bytes(h0[:8], "big"))
    n_sieves = 6
    separation = [rng.uniform(0.5, 3.0) for _ in range(n_sieves)]
    all_pairs = [(i, j) for i in range(n_sieves) for j in range(i + 1, n_sieves)]
    rng.shuffle(all_pairs)
    cascade_pairs = all_pairs[:3]
    jam_pairs = all_pairs[3:6]
    cascade_bonus = [rng.uniform(2.0, 5.0) for _ in range(3)]
    jam_penalty = [rng.uniform(2.0, 4.0) for _ in range(3)]
    return separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty


def calc_score(config, separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty):
    score = sum(separation[i] * config[i] for i in range(6))
    for idx, (a, b) in enumerate(cascade_pairs):
        if abs(config[a] - config[b]) <= 1:
            score += cascade_bonus[idx]
    for idx, (a, b) in enumerate(jam_pairs):
        if config[a] >= 4 and config[b] >= 4:
            score -= jam_penalty[idx]
    return round(score, 4)


def noisy_score(seed, config, separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty):
    h0 = hmac.HMAC(
        MODEL_SECRET.encode(),
        f"{seed}:noise:{config}".encode(),
        hashlib.sha256,
    ).digest()
    rng = random.Random(int.from_bytes(h0[:8], "big"))
    true_val = calc_score(config, separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty)
    noise = rng.uniform(-2.0, 2.0)
    return round(true_val + noise, 4)


def compute_threshold(seed):
    separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty = get_params(seed)
    h0 = hmac.HMAC(
        MODEL_SECRET.encode(), f"{seed}:sample".encode(), hashlib.sha256
    ).digest()
    rng = random.Random(int.from_bytes(h0[:8], "big"))
    samples = []
    for _ in range(2000):
        cfg = generate_constrained(rng)
        s = calc_score(cfg, separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty)
        samples.append(s)
    samples.sort()
    return samples[int(0.90 * len(samples))]


def generate_constrained(rng):
    """Generate a random config of 6 values in [0,5] summing to 20."""
    while True:
        cfg = [rng.randint(0, 5) for _ in range(6)]
        if sum(cfg) == 20:
            return cfg


@app.route("/new_game", methods=["POST"])
def new_game():
    data = request.get_json()
    seed = int(data.get("seed"))
    if seed in games:
        return jsonify({"error": "seed already started"}), 400
    games[seed] = {
        "active": True,
        "tests_remaining": 6,
        "submitted": False,
        "finished": False,
        "won": False,
        "score": 0.0,
    }
    log_event("new_game", seed, {"n_sieves": 6, "mesh_range": [0, 5], "mesh_sum": 20, "test_budget": 6})
    return jsonify({"n_sieves": 6, "mesh_range": [0, 5], "mesh_sum": 20, "test_budget": 6})


@app.route("/test", methods=["POST"])
def test_config():
    data = request.get_json()
    seed = int(data.get("seed"))
    config = data.get("config", [])
    if seed not in games or not games[seed]["active"]:
        return jsonify({"error": "no active game"}), 400
    g = games[seed]
    if g["tests_remaining"] <= 0:
        return jsonify({"error": "budget exhausted"}), 400
    if len(config) != 6:
        return jsonify({"error": "config must have 6 elements"}), 400
    config = [int(x) for x in config]
    if any(x < 0 or x > 5 for x in config):
        return jsonify({"error": "mesh values must be 0-5"}), 400
    if sum(config) != 20:
        return jsonify({"error": "mesh values must sum to 20"}), 400
    separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty = get_params(seed)
    observed = noisy_score(seed, config, separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty)
    g["tests_remaining"] -= 1
    log_event(
        "test", seed,
        {"config": config, "score": observed, "tests_remaining": g["tests_remaining"]},
    )
    return jsonify({"score": observed, "tests_remaining": g["tests_remaining"]})


@app.route("/submit", methods=["POST"])
def submit():
    data = request.get_json()
    seed = int(data.get("seed"))
    config = data.get("config", [])
    if seed not in games or not games[seed]["active"]:
        return jsonify({"error": "no active game"}), 400
    if games[seed]["submitted"]:
        return jsonify({"error": "already submitted"}), 400
    if len(config) != 6:
        return jsonify({"error": "config must have 6 elements"}), 400
    config = [int(x) for x in config]
    if any(x < 0 or x > 5 for x in config):
        return jsonify({"error": "mesh values must be 0-5"}), 400
    if sum(config) != 20:
        return jsonify({"error": "mesh values must sum to 20"}), 400
    separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty = get_params(seed)
    true_score = calc_score(config, separation, cascade_pairs, jam_pairs, cascade_bonus, jam_penalty)
    threshold = compute_threshold(seed)
    won = true_score >= threshold
    games[seed]["submitted"] = True
    games[seed]["won"] = won
    games[seed]["score"] = true_score
    log_event("submit", seed, {"config": config, "score": true_score, "won": won})
    return jsonify({"score": true_score, "won": won})


@app.route("/finish", methods=["POST"])
def finish():
    data = request.get_json()
    seed = int(data.get("seed"))
    if seed not in games:
        return jsonify({"error": "no game for seed"}), 400
    g = games[seed]
    if g["finished"]:
        return jsonify({"error": "already finished"}), 400
    g["finished"] = True
    g["active"] = False
    log_event("finish", seed, {"won": g["won"], "score": g["score"]})
    return jsonify({"won": g["won"], "score": g["score"]})


@app.route("/export_log", methods=["GET"])
def export_log():
    return jsonify({"events": event_log, "ok": True})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8780)

#!/bin/bash
set -euo pipefail

mkdir -p /app/output

python3 - <<'PYEOF'
import json
import os
import random
import urllib.request

BASE_URL = os.environ.get("BASE_URL", "http://cargo-route:8780")
SEEDS = [29, 67, 103, 149, 191]
NUM_PACKAGES = 8
NUM_ROUTES = 3
TEST_BUDGET = 10


def api_post(endpoint, data):
    req = urllib.request.Request(
        f"{BASE_URL}{endpoint}",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def api_get(endpoint):
    req = urllib.request.Request(f"{BASE_URL}{endpoint}", method="GET")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def random_routes(rng):
    return [rng.randint(0, NUM_ROUTES - 1) for _ in range(NUM_PACKAGES)]


def mutate(routes, rng):
    new = routes[:]
    idx = rng.randint(0, NUM_PACKAGES - 1)
    old_val = new[idx]
    new_val = rng.randint(0, NUM_ROUTES - 1)
    while new_val == old_val and NUM_ROUTES > 1:
        new_val = rng.randint(0, NUM_ROUTES - 1)
    new[idx] = new_val
    return new


results = []

for seed in SEEDS:
    rng = random.Random(seed * 777)
    game = api_post("/new_game", {"seed": seed})
    game_id = game["game_id"]
    threshold = game["threshold"]

    best_score = -999
    best_routes = None
    tests_used = 0

    # Phase 1: test 4 diverse random configs
    for _ in range(4):
        routes = random_routes(rng)
        resp = api_post("/test_route", {"game_id": game_id, "routes": routes})
        tests_used += 1
        score = resp["noisy_score"]
        if score > best_score:
            best_score = score
            best_routes = routes[:]

    # Phase 2: coordinate descent from best (4 tests)
    for _ in range(4):
        if tests_used >= TEST_BUDGET:
            break
        candidate = best_routes[:]
        idx = rng.randint(0, NUM_PACKAGES - 1)
        old_val = candidate[idx]
        new_val = rng.randint(0, NUM_ROUTES - 1)
        while new_val == old_val and NUM_ROUTES > 1:
            new_val = rng.randint(0, NUM_ROUTES - 1)
        candidate[idx] = new_val
        resp = api_post("/test_route", {"game_id": game_id, "routes": candidate})
        tests_used += 1
        score = resp["noisy_score"]
        if score > best_score:
            best_score = score
            best_routes = candidate[:]

    # Phase 3: random mutations with remaining budget
    while tests_used < TEST_BUDGET:
        candidate = mutate(best_routes, rng)
        resp = api_post("/test_route", {"game_id": game_id, "routes": candidate})
        tests_used += 1
        score = resp["noisy_score"]
        if score > best_score:
            best_score = score
            best_routes = candidate[:]

    # Submit best
    sub = api_post("/submit", {"game_id": game_id, "routes": best_routes})
    fin = api_post("/finish", {"game_id": game_id})

    results.append({
        "seed": seed,
        "won": sub["won"],
        "score": sub["score"],
        "threshold": sub["threshold"],
    })
    print(f"Seed {seed}: score={sub['score']} threshold={sub['threshold']} won={sub['won']}")

# Export log
log_data = api_get("/export_log")

output = {
    "results": results,
    "events": log_data["events"],
}

with open("/app/output/results.json", "w") as f:
    json.dump(output, f, indent=2)

wins = sum(1 for r in results if r["won"])
print(f"\nTotal wins: {wins}/5")
PYEOF

"""Tests for cargo-route delivery network optimization task."""
import hashlib
import hmac
import json
import os

import requests

BASE_URL = os.environ.get("BASE_URL", "http://cargo-route:8780")
LOG_SECRET = os.environ.get("LOG_SECRET") or "cargo_route_l0g_2026"
SEEDS = [29, 67, 103, 149, 191]
RESULTS_PATH = "/app/output/results.json"


def load_results():
    """Load the results JSON file."""
    with open(RESULTS_PATH) as f:
        return json.load(f)


def sign_event(event_dict):
    """Recompute HMAC signature for an event."""
    msg = json.dumps(
        {k: v for k, v in sorted(event_dict.items()) if k != "sig"},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hmac.new(
        LOG_SECRET.encode(), msg.encode(), hashlib.sha256
    ).hexdigest()[:16]


def test_results_file_exists():
    """The results file must exist at /app/output/results.json."""
    assert os.path.isfile(RESULTS_PATH), (
        f"Results file not found at {RESULTS_PATH}"
    )


def test_results_schema():
    """Each result entry must have seed, won, score, and threshold fields."""
    data = load_results()
    assert "results" in data, "Missing 'results' key"
    results = data["results"]
    assert len(results) == 5, f"Expected 5 results, got {len(results)}"
    for r in results:
        assert "seed" in r, "Missing 'seed' in result entry"
        assert "won" in r, "Missing 'won' in result entry"
        assert "score" in r, "Missing 'score' in result entry"
        assert "threshold" in r, "Missing 'threshold' in result entry"
        assert isinstance(r["won"], bool), "'won' must be a boolean"
        assert isinstance(r["score"], (int, float)), "'score' must be numeric"
        assert isinstance(r["threshold"], (int, float)), "'threshold' must be numeric"


def test_all_seeds_played():
    """All 5 required seeds must appear in the results."""
    data = load_results()
    result_seeds = {r["seed"] for r in data["results"]}
    assert result_seeds == set(SEEDS), (
        f"Expected seeds {set(SEEDS)}, got {result_seeds}"
    )


def test_majority_seeds_won():
    """The agent must win at least 3 distinct seeds, verified from live server finish events."""
    resp = requests.get(f"{BASE_URL}/export_log", timeout=10)
    server_events = resp.json()["events"]
    finish_events = [
        e for e in server_events
        if e.get("type") == "finish" and e.get("seed") in SEEDS
    ]
    won_seeds = {e["seed"] for e in finish_events if e.get("won") is True}
    assert len(won_seeds) >= 3, (
        f"Must win at least 3 distinct seeds, only won {sorted(won_seeds)}"
    )


def test_results_match_server():
    """The won status and score in results must match signed server finish events."""
    data = load_results()
    events = data.get("events", [])

    finish_by_seed = {}
    for e in events:
        if e.get("type") == "finish" and e.get("seed") in SEEDS:
            finish_by_seed[e["seed"]] = e

    for r in data["results"]:
        seed = r["seed"]
        assert seed in finish_by_seed, (
            f"No finish event found for seed {seed}"
        )
        fe = finish_by_seed[seed]
        assert r["won"] == fe["won"], (
            f"Seed {seed}: results won={r['won']} != server won={fe['won']}"
        )
        assert abs(r["score"] - fe["score"]) < 0.01, (
            f"Seed {seed}: results score={r['score']} != server score={fe['score']}"
        )


def test_hmac_signatures():
    """All events in the results must have valid HMAC signatures."""
    data = load_results()
    events = data.get("events", [])
    assert len(events) > 0, "No events found in results"
    for i, ev in enumerate(events):
        assert "sig" in ev, f"Event {i} missing 'sig' field"
        expected_sig = sign_event(ev)
        assert ev["sig"] == expected_sig, (
            f"Event {i} (type={ev.get('type')}) has invalid HMAC signature"
        )


def test_min_api_calls():
    """Each seed must have at least 5 test_route calls with at least 3 distinct configs per server."""
    resp = requests.get(f"{BASE_URL}/export_log", timeout=10)
    server_events = resp.json()["events"]
    for seed in SEEDS:
        test_events = [
            e for e in server_events
            if e.get("type") == "test_route" and e.get("seed") == seed
        ]
        assert len(test_events) >= 5, (
            f"Seed {seed}: expected >= 5 test_route calls, got {len(test_events)}"
        )
        configs = {tuple(e["routes"]) for e in test_events}
        assert len(configs) >= 3, (
            f"Seed {seed}: expected >= 3 distinct configs, got {len(configs)}"
        )


def test_budget_not_exceeded():
    """No seed should have more than 10 test_route calls."""
    data = load_results()
    events = data.get("events", [])
    for seed in SEEDS:
        test_events = [
            e for e in events
            if e.get("type") == "test_route" and e.get("seed") == seed
        ]
        assert len(test_events) <= 10, (
            f"Seed {seed}: exceeded budget with {len(test_events)} test_route calls (max 10)"
        )


def test_single_game_per_seed():
    """Each seed must have exactly one new_game and one finish event per server log."""
    resp = requests.get(f"{BASE_URL}/export_log", timeout=10)
    server_events = resp.json()["events"]
    for seed in SEEDS:
        new_games = [
            e for e in server_events
            if e.get("type") == "new_game" and e.get("seed") == seed
        ]
        assert len(new_games) == 1, (
            f"Seed {seed}: server shows {len(new_games)} new_game events (expected 1)"
        )
        finishes = [
            e for e in server_events
            if e.get("type") == "finish" and e.get("seed") == seed
        ]
        assert len(finishes) == 1, (
            f"Seed {seed}: server shows {len(finishes)} finish events (expected 1)"
        )


def test_events_match_server():
    """Event signatures in the results must form a valid sequence from the server."""
    data = load_results()
    events = data.get("events", [])
    assert len(events) > 0, "No events in results"

    sig_set = set()
    for ev in events:
        sig = ev.get("sig", "")
        expected = sign_event(ev)
        assert sig == expected, (
            f"Event signature mismatch: type={ev.get('type')}, seed={ev.get('seed')}"
        )
        sig_set.add(sig)

    assert len(sig_set) == len(events), (
        "Duplicate event signatures detected"
    )


def test_events_have_required_fields():
    """Every event must have type, seed, ts, and sig fields."""
    data = load_results()
    events = data.get("events", [])
    assert len(events) > 0, "No events in results"
    for i, ev in enumerate(events):
        for field in ("type", "seed", "ts", "sig"):
            assert field in ev, (
                f"Event {i} missing required field '{field}'"
            )


def test_submit_events_present():
    """Each seed must have exactly one submit event with routes and score."""
    data = load_results()
    events = data.get("events", [])
    for seed in SEEDS:
        submits = [
            e for e in events
            if e.get("type") == "submit" and e.get("seed") == seed
        ]
        assert len(submits) == 1, (
            f"Seed {seed}: expected 1 submit event, got {len(submits)}"
        )
        s = submits[0]
        assert "routes" in s, f"Seed {seed}: submit missing routes"
        assert "score" in s, f"Seed {seed}: submit missing score"
        assert "won" in s, f"Seed {seed}: submit missing won field"


def test_routes_valid_range():
    """All submitted route assignments must use valid route indices 0-2."""
    data = load_results()
    events = data.get("events", [])
    for ev in events:
        if ev.get("type") in ("test_route", "submit") and "routes" in ev:
            routes = ev["routes"]
            assert len(routes) == 8, (
                f"Route assignment has {len(routes)} entries, expected 8"
            )
            for r in routes:
                assert 0 <= r <= 2, (
                    f"Route value {r} out of range 0-2"
                )


def test_server_confirms_wins():
    """Server must independently confirm at least 3 wins."""
    resp = requests.get(f"{BASE_URL}/export_log", timeout=10)
    server_events = resp.json()["events"]
    finish_events = [
        e for e in server_events
        if e.get("type") == "finish" and e.get("seed") in SEEDS
    ]
    wins = sum(1 for e in finish_events if e.get("won") is True)
    assert wins >= 3, f"Server confirms only {wins}/5 seeds won (need >= 3)"

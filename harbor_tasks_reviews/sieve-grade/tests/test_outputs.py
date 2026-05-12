import hashlib
import hmac
import json
import os

import requests

RESULTS_FILE = "/app/output/results.json"
BASE_URL = os.environ.get("BASE_URL", "http://sieve-grade:8780")
LOG_SECRET = os.environ.get("LOG_SECRET") or "sieve_grade_l0g_2026"
SEEDS = [31, 71, 107, 149, 193]


def load_results():
    with open(RESULTS_FILE) as f:
        return json.load(f)


def verify_sig(ev):
    ev_copy = {k: v for k, v in ev.items() if k != "sig"}
    msg = json.dumps(ev_copy, sort_keys=True)
    expected = hmac.HMAC(LOG_SECRET.encode(), msg.encode(), hashlib.sha256).hexdigest()[:16]
    return ev.get("sig") == expected


def test_results_file_exists():
    """Results file exists at /app/output/results.json."""
    assert os.path.exists(RESULTS_FILE), "results.json not found"


def test_results_schema():
    """Results file has correct schema with results list and events list."""
    data = load_results()
    assert "results" in data
    assert "events" in data
    assert isinstance(data["results"], list)
    assert isinstance(data["events"], list)
    assert len(data["events"]) > 0
    assert len(data["results"]) == len(SEEDS), (
        f"Expected {len(SEEDS)} results, got {len(data['results'])}"
    )
    for r in data["results"]:
        assert "seed" in r
        assert "won" in r
        assert "config" in r


def test_results_match_server():
    """Results array won/config must match server submit events."""
    data = load_results()
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    submit_by_seed = {
        e["seed"]: e for e in events if e["type"] == "submit" and e["seed"] in SEEDS
    }
    for res in data["results"]:
        seed = res["seed"]
        assert seed in submit_by_seed, f"No server submit event for seed {seed}"
        srv = submit_by_seed[seed]
        assert res["won"] == srv["won"], (
            f"Seed {seed}: results won={res['won']} != server won={srv['won']}"
        )
        assert res["config"] == srv["config"], (
            f"Seed {seed}: results config doesn't match server submit config"
        )


def test_majority_seeds_won():
    """At least 3 of 5 seeds were won according to server finish events."""
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    finish_events = [e for e in events if e["type"] == "finish" and e["seed"] in SEEDS]
    wins = sum(1 for e in finish_events if e.get("won") is True)
    assert wins >= 3, f"Only {wins}/5 seeds won (need >=3)"


def test_minimum_evaluations():
    """Each seed has at least 3 test calls with at least 3 distinct configs."""
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    for seed in SEEDS:
        test_events = [e for e in events if e["type"] == "test" and e["seed"] == seed]
        assert len(test_events) >= 3, f"Seed {seed}: only {len(test_events)} test calls (need >=3)"
        configs = {tuple(e["config"]) for e in test_events}
        assert len(configs) >= 3, f"Seed {seed}: only {len(configs)} distinct configs (need >=3)"


def test_submitted_config_was_tested():
    """The submitted config for each seed was previously tested."""
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    for seed in SEEDS:
        test_events = [e for e in events if e["type"] == "test" and e["seed"] == seed]
        submit_events = [e for e in events if e["type"] == "submit" and e["seed"] == seed]
        if not submit_events:
            continue
        submitted_cfg = tuple(submit_events[0]["config"])
        tested_cfgs = {tuple(e["config"]) for e in test_events}
        assert submitted_cfg in tested_cfgs, (
            f"Seed {seed}: submitted config {submitted_cfg} was never tested"
        )


def test_budget_not_exceeded():
    """Each seed uses at most 6 test calls."""
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    for seed in SEEDS:
        count = sum(1 for e in events if e["type"] == "test" and e["seed"] == seed)
        assert count <= 6, f"Seed {seed} exceeded budget: {count} tests"


def test_config_constraint():
    """All submitted and tested configs have mesh values 0-5 summing to 20."""
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    for ev in events:
        if ev["type"] in ("test", "submit") and "config" in ev:
            cfg = ev["config"]
            assert len(cfg) == 6, f"Config length {len(cfg)} != 6"
            assert all(0 <= v <= 5 for v in cfg), f"Config values out of range: {cfg}"
            assert sum(cfg) == 20, f"Config sum {sum(cfg)} != 20"


def test_single_game_per_seed():
    """Each seed has exactly 1 new_game, 1 submit, and 1 finish event."""
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    for seed in SEEDS:
        ng = sum(1 for e in events if e["type"] == "new_game" and e["seed"] == seed)
        sub = sum(1 for e in events if e["type"] == "submit" and e["seed"] == seed)
        fin = sum(1 for e in events if e["type"] == "finish" and e["seed"] == seed)
        assert ng == 1, f"Seed {seed}: {ng} new_game events (expected 1)"
        assert sub == 1, f"Seed {seed}: {sub} submit events (expected 1)"
        assert fin == 1, f"Seed {seed}: {fin} finish events (expected 1)"


def test_no_extra_seeds():
    """Only the expected seeds appear in the event log."""
    r = requests.get(f"{BASE_URL}/export_log")
    events = r.json()["events"]
    seen_seeds = {e["seed"] for e in events if "seed" in e}
    extra = seen_seeds - set(SEEDS)
    assert not extra, f"Unexpected seeds in log: {extra}"


def test_reported_events_match_server():
    """Reported events match server log and all have valid HMAC signatures."""
    data = load_results()
    reported = data["events"]
    r = requests.get(f"{BASE_URL}/export_log")
    server_events = r.json()["events"]
    assert len(reported) == len(server_events), (
        f"Event count mismatch: reported {len(reported)}, server {len(server_events)}"
    )
    for rep, srv in zip(reported, server_events):
        assert rep == srv, f"Event mismatch: reported {rep} != server {srv}"
    for ev in server_events:
        assert verify_sig(ev), (
            f"Invalid HMAC signature on event type={ev.get('type')} seed={ev.get('seed')}"
        )

"""
Test suite for java-service-health-check-optimizer.

Tests:
1. Input file integrity (SHA256)
2. Scoring model integrity (SHA256)
3. Output files exist
4. health_check_plan.jsonl — correct number of entries, no duplicates
5. Schema validation — all required fields, valid types and ranges
6. Hard constraints — total check RPS within budget, critical class count within limit
7. Coverage — all mission-critical services monitored at "critical" or "important"
8. Score threshold — final adjusted score >= 0.72
"""

import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, "/tests")

INPUT_DIR  = "/app/task_file/input_data"
OUTPUT_DIR = "/app/task_file/output_data"


# ── Helpers ────────────────────────────────────────────────────────────────────

def load_jsonl(path):
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_json(path):
    with open(path) as f:
        return json.load(f)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ── Test 1: Input file integrity ───────────────────────────────────────────────

INPUT_HASHES = {
    "services.jsonl":       "8f6512ce233d1fdb49fff2c37cf48cef5e576c8aafd2674b413c4bdd974aefb4",
    "cluster_config.json":  "1c4b785f1d129390dad53cc19eac9516bc9eba46c9eaf1d751a4f5b0c39de989",
    "sla_config.json":      "523005c6601101ed29258cdb33b15bbe74738a527360519c0348b3fa697b2c89",
}


@pytest.mark.parametrize("fname,expected_hash", INPUT_HASHES.items())
def test_input_file_integrity(fname, expected_hash):
    """Input files must not be modified."""
    fpath = os.path.join(INPUT_DIR, fname)
    assert os.path.exists(fpath), f"Input file missing: {fname}"
    actual = sha256_file(fpath)
    assert actual == expected_hash, (
        f"Input file {fname} was modified! "
        f"Expected {expected_hash}, got {actual}"
    )


# ── Test 2: Scoring model integrity ───────────────────────────────────────────

def test_scoring_model_not_modified():
    """model.py must not be modified (SHA-256 integrity check)."""
    expected = "69ed3597b0769d4d5813b9b2e25d9001f2628236609de16a496d696d009735f2"
    actual = sha256_file("/app/task_file/scripts/model.py")
    assert actual == expected, (
        f"model.py has been modified! Expected {expected}, got {actual}"
    )


# ── Test 3: Output files exist ─────────────────────────────────────────────────

def test_plan_file_exists():
    """health_check_plan.jsonl must exist in the output directory."""
    path = os.path.join(OUTPUT_DIR, "health_check_plan.jsonl")
    assert os.path.exists(path), "health_check_plan.jsonl not found in output_data/"


def test_summary_file_exists():
    """cluster_summary.json must exist in the output directory."""
    path = os.path.join(OUTPUT_DIR, "cluster_summary.json")
    assert os.path.exists(path), "cluster_summary.json not found in output_data/"


def test_summary_required_fields():
    """cluster_summary.json must contain all required fields with valid values."""
    summary = load_json(os.path.join(OUTPUT_DIR, "cluster_summary.json"))
    required = {
        "total_services", "critical_class_count", "important_class_count",
        "normal_class_count", "best_effort_class_count",
        "total_check_rps", "avg_check_interval_sec",
    }
    missing = required - set(summary.keys())
    assert not missing, f"cluster_summary.json missing fields: {missing}"
    assert summary["total_services"] == 280, (
        f"total_services must be 280, got {summary['total_services']}"
    )
    count_sum = (summary["critical_class_count"] + summary["important_class_count"] +
                 summary["normal_class_count"] + summary["best_effort_class_count"])
    assert count_sum == 280, f"health class counts must sum to 280, got {count_sum}"


# ── Test 4: Plan entry count and uniqueness ────────────────────────────────────

def test_plan_entry_count():
    """health_check_plan.jsonl must contain exactly 280 entries (one per service)."""
    services = load_jsonl(os.path.join(INPUT_DIR, "services.jsonl"))
    plan     = load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))
    assert len(plan) == len(services), (
        f"Expected {len(services)} plan entries, got {len(plan)}"
    )


def test_plan_no_duplicate_service_ids():
    """Each service_id must appear exactly once in the plan."""
    plan = load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))
    ids  = [e["service_id"] for e in plan]
    seen = set()
    dupes = []
    for sid in ids:
        if sid in seen:
            dupes.append(sid)
        seen.add(sid)
    assert not dupes, f"Duplicate service_ids: {dupes[:5]}"


def test_plan_service_ids_all_valid():
    """Every service_id in the plan must exist in services.jsonl."""
    services = load_jsonl(os.path.join(INPUT_DIR, "services.jsonl"))
    plan     = load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))
    valid_ids  = {s["service_id"] for s in services}
    unknown    = [e["service_id"] for e in plan if e["service_id"] not in valid_ids]
    assert not unknown, f"Unknown service_ids in plan: {unknown[:5]}"


# ── Test 5: Schema validation ──────────────────────────────────────────────────

@pytest.fixture(scope="module")
def plan_data():
    return load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))


@pytest.fixture(scope="module")
def config_data():
    return load_json(os.path.join(INPUT_DIR, "cluster_config.json"))


def test_required_fields(plan_data):
    """Every plan entry must have exactly the required fields."""
    required = {"service_id", "check_interval_sec", "check_timeout_sec",
                "failure_threshold", "health_class"}
    for entry in plan_data:
        missing = required - set(entry.keys())
        assert not missing, f"Entry {entry.get('service_id','?')} missing fields: {missing}"
        extra   = set(entry.keys()) - required
        assert not extra, f"Entry {entry.get('service_id','?')} has unexpected fields: {extra}"


def test_valid_check_interval(plan_data, config_data):
    """check_interval_sec must be an integer within [min_check_interval_sec, max_check_interval_sec]."""
    lo = config_data["min_check_interval_sec"]
    hi = config_data["max_check_interval_sec"]
    for entry in plan_data:
        ci = entry["check_interval_sec"]
        assert isinstance(ci, int), f"{entry['service_id']}: check_interval_sec must be int, got {type(ci)}"
        assert lo <= ci <= hi, f"{entry['service_id']}: check_interval_sec={ci} out of [{lo},{hi}]"


def test_valid_check_timeout(plan_data, config_data):
    """check_timeout_sec must be an integer within [min_check_timeout_sec, max_check_timeout_sec]."""
    lo = config_data["min_check_timeout_sec"]
    hi = config_data["max_check_timeout_sec"]
    for entry in plan_data:
        ct = entry["check_timeout_sec"]
        assert isinstance(ct, int), f"{entry['service_id']}: check_timeout_sec must be int, got {type(ct)}"
        assert lo <= ct <= hi, f"{entry['service_id']}: check_timeout_sec={ct} out of [{lo},{hi}]"


def test_valid_failure_threshold(plan_data, config_data):
    """failure_threshold must be an integer within [min_failure_threshold, max_failure_threshold]."""
    lo = config_data["min_failure_threshold"]
    hi = config_data["max_failure_threshold"]
    for entry in plan_data:
        ft = entry["failure_threshold"]
        assert isinstance(ft, int), f"{entry['service_id']}: failure_threshold must be int, got {type(ft)}"
        assert lo <= ft <= hi, f"{entry['service_id']}: failure_threshold={ft} out of [{lo},{hi}]"


def test_valid_health_class(plan_data, config_data):
    """health_class must be one of the valid_health_classes."""
    valid = set(config_data["valid_health_classes"])
    for entry in plan_data:
        hc = entry["health_class"]
        assert hc in valid, f"{entry['service_id']}: health_class='{hc}' not in {sorted(valid)}"


# ── Test 6: Hard constraints ───────────────────────────────────────────────────

def test_total_check_rps_within_budget(plan_data, config_data):
    """Sum of 1/check_interval_sec across all services must not exceed max_check_rps * 1.02."""
    max_rps    = config_data["max_check_rps"]
    total_rps  = sum(1.0 / e["check_interval_sec"] for e in plan_data)
    budget     = max_rps * 1.02
    assert total_rps <= budget, (
        f"Total check RPS {total_rps:.3f} exceeds budget {budget:.3f} "
        f"(max_check_rps={max_rps})"
    )


def test_critical_class_count_within_limit(plan_data, config_data):
    """Number of services with health_class='critical' must not exceed max_critical_class_count."""
    max_crit    = config_data["max_critical_class_count"]
    crit_count  = sum(1 for e in plan_data if e["health_class"] == "critical")
    assert crit_count <= max_crit, (
        f"critical class count {crit_count} exceeds max_critical_class_count {max_crit}"
    )


# ── Test 7: Mission-critical coverage ─────────────────────────────────────────

def test_mission_critical_coverage():
    """All mission-critical services must have health_class 'critical' or 'important'."""
    services = load_jsonl(os.path.join(INPUT_DIR, "services.jsonl"))
    plan     = load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))
    plan_map = {e["service_id"]: e for e in plan}

    mc_svcs    = [s for s in services if s["is_mission_critical"]]
    violations = [
        s["service_id"]
        for s in mc_svcs
        if plan_map.get(s["service_id"], {}).get("health_class", "") not in ("critical", "important")
    ]
    assert len(violations) == 0, (
        f"{len(violations)} mission-critical services assigned inadequate health_class: "
        f"{violations[:5]}"
    )


# ── Test 8: Summary accuracy ───────────────────────────────────────────────────

def test_summary_class_counts_match_plan():
    """cluster_summary.json class counts must match the actual plan entries."""
    plan    = load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))
    summary = load_json(os.path.join(OUTPUT_DIR, "cluster_summary.json"))
    actual = {"critical": 0, "important": 0, "normal": 0, "best_effort": 0}
    for e in plan:
        actual[e["health_class"]] = actual.get(e["health_class"], 0) + 1
    assert summary["critical_class_count"] == actual["critical"], (
        f"critical_class_count mismatch: summary={summary['critical_class_count']} "
        f"vs plan={actual['critical']}"
    )
    assert summary["important_class_count"] == actual["important"], (
        f"important_class_count mismatch: summary={summary['important_class_count']} "
        f"vs plan={actual['important']}"
    )
    assert summary["normal_class_count"] == actual["normal"], (
        f"normal_class_count mismatch: summary={summary['normal_class_count']} "
        f"vs plan={actual['normal']}"
    )
    assert summary["best_effort_class_count"] == actual["best_effort"], (
        f"best_effort_class_count mismatch: summary={summary['best_effort_class_count']} "
        f"vs plan={actual['best_effort']}"
    )


def test_summary_rps_matches_plan():
    """cluster_summary.json total_check_rps must be within 1% of the computed sum."""
    plan = load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))
    summary = load_json(os.path.join(OUTPUT_DIR, "cluster_summary.json"))
    computed = sum(1.0 / e["check_interval_sec"] for e in plan)
    reported = summary["total_check_rps"]
    assert abs(reported - computed) <= computed * 0.01 + 0.001, (
        f"total_check_rps mismatch: summary={reported:.4f} vs computed={computed:.4f}"
    )


def test_summary_avg_interval_matches_plan():
    """cluster_summary.json avg_check_interval_sec must be within 1% of the computed average."""
    plan = load_jsonl(os.path.join(OUTPUT_DIR, "health_check_plan.jsonl"))
    summary = load_json(os.path.join(OUTPUT_DIR, "cluster_summary.json"))
    computed = sum(e["check_interval_sec"] for e in plan) / len(plan)
    reported = summary["avg_check_interval_sec"]
    assert abs(reported - computed) <= computed * 0.01 + 0.1, (
        f"avg_check_interval_sec mismatch: summary={reported:.2f} vs computed={computed:.2f}"
    )


# ── Test 9: Score threshold ────────────────────────────────────────────────────

def test_total_score():
    """Final adjusted score (after HAIRCUT and gates) must be >= 0.72."""
    import model_for_tests as mft
    result = mft.evaluate(INPUT_DIR, OUTPUT_DIR)
    score  = result.get("total_score", 0.0)
    assert score >= 0.72, (
        f"Score {score:.4f} is below the required threshold 0.72. "
        f"Details: {result}"
    )


def test_timeout_fitness_score():
    """timeout_fitness_score must be >= 0.55 — requires per-service timeout calibration."""
    import model_for_tests as mft
    result = mft.evaluate(INPUT_DIR, OUTPUT_DIR)
    sub = result.get("timeout_fitness_score", 0.0)
    assert sub >= 0.55, (
        f"timeout_fitness_score={sub:.4f} < 0.55. "
        "Set check_timeout_sec proportional to each service's avg_response_time_ms."
    )


def test_detection_speed_score():
    """detection_speed_score must be >= 0.65 — requires efficient use of the RPS budget."""
    import model_for_tests as mft
    result = mft.evaluate(INPUT_DIR, OUTPUT_DIR)
    sub = result.get("detection_speed_score", 0.0)
    assert sub >= 0.65, (
        f"detection_speed_score={sub:.4f} < 0.65. "
        "Allocate shorter check intervals to high-importance services within the RPS budget."
    )

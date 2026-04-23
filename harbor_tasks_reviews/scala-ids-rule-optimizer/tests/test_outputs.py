"""
6-class test suite for scala-ids-rule-optimizer.
Uses model_for_tests.py (stricter penalties) for score thresholds.
"""

import hashlib
import json
import os
import sys

import pytest

INPUT  = "/app/task_file/input_data"
OUTPUT = "/app/task_file/output_data"
TESTS  = os.path.dirname(__file__)

sys.path.insert(0, "/app/task_file/scripts")
sys.path.insert(0, TESTS)
import model_for_tests as mft  # noqa: E402
import model as base_model  # noqa: E402


# ── helpers ──────────────────────────────────────────────────────────────────

def _load(fname):
    with open(os.path.join(INPUT, fname)) as f:
        return json.load(f)

def _load_output():
    path = os.path.join(OUTPUT, "rule_config.json")
    assert os.path.exists(path), "output_data/rule_config.json does not exist"
    with open(path) as f:
        return json.load(f)

def _cfg_map():
    return {e["id"]: e for e in _load_output()}

def _rules_map():
    return {r["id"]: r for r in _load("rules.json")}

def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ── Class 1: Input Integrity ─────────────────────────────────────────────────

# Baseline hashes — must match generate_data.py output (seed=20240901).
_BASELINE_HASHES = {
    "rules.json":       "78a750e1ab67d99729515595871e8d4d1852b9b9f90f0d69e90d69278f9e6d28",
    "records.json":     "7ee693e64d9b76dff1f33a936f4e482a2318ad085d98eeb5161ed111ce0b36ef",
    "conflicts.json":   "cd8922bb35b621560a9a810ab58eef796a805ebbef709704010757b783848dd5",
    "groups.json":      "ec71d3d104bb188e301bd19b88f5c6e17165060a9f58b6497d013cc9233e1f8a",
    "constraints.json": "42e0a829f231e812b16c49ed475acc1f9717179e6f7d9981f9ab0fd1edd24144",
}


class TestInputIntegrity:
    """Input files must not be modified; SHA-256 must match the build-time baseline."""

    def test_input_files_exist(self):
        for fname in _BASELINE_HASHES:
            assert os.path.exists(os.path.join(INPUT, fname)), f"{fname} missing"

    def test_rules_json_not_tampered(self):
        actual = _sha256(os.path.join(INPUT, "rules.json"))
        assert actual == _BASELINE_HASHES["rules.json"], \
            "rules.json has been modified (hash mismatch)"

    def test_records_json_not_tampered(self):
        actual = _sha256(os.path.join(INPUT, "records.json"))
        assert actual == _BASELINE_HASHES["records.json"], \
            "records.json has been modified (hash mismatch)"

    def test_conflicts_json_not_tampered(self):
        actual = _sha256(os.path.join(INPUT, "conflicts.json"))
        assert actual == _BASELINE_HASHES["conflicts.json"], \
            "conflicts.json has been modified (hash mismatch)"

    def test_constraints_json_not_tampered(self):
        actual = _sha256(os.path.join(INPUT, "constraints.json"))
        assert actual == _BASELINE_HASHES["constraints.json"], \
            "constraints.json has been modified (hash mismatch)"


# ── Class 2: Output Exists ────────────────────────────────────────────────────

class TestOutputExists:
    def test_rule_config_exists(self):
        assert os.path.exists(os.path.join(OUTPUT, "rule_config.json")), \
            "output_data/rule_config.json not found"

    def test_rule_config_is_valid_json(self):
        path = os.path.join(OUTPUT, "rule_config.json")
        with open(path) as f:
            data = json.load(f)
        assert isinstance(data, list), "rule_config.json must be a JSON array"

    def test_rule_config_has_400_entries(self):
        cfg = _load_output()
        assert len(cfg) == 400, f"Expected 400 entries, got {len(cfg)}"


# ── Class 3: Output Schema ────────────────────────────────────────────────────

class TestOutputSchema:
    def test_all_fields_present(self):
        cfg = _load_output()
        for entry in cfg:
            for field in ("id", "enabled", "threshold_param", "priority", "routing_tier"):
                assert field in entry, f"Entry {entry.get('id','?')} missing field '{field}'"

    def test_enabled_is_boolean(self):
        for entry in _load_output():
            assert isinstance(entry["enabled"], bool), \
                f"Rule {entry['id']}: 'enabled' must be bool"

    def test_threshold_param_in_range(self):
        for entry in _load_output():
            tp = entry["threshold_param"]
            assert 0.5 <= tp <= 2.0, \
                f"Rule {entry['id']}: threshold_param={tp} out of [0.5, 2.0]"

    def test_priority_unique_and_in_range(self):
        cfg  = _load_output()
        prios = [e["priority"] for e in cfg]
        assert len(set(prios)) == 400, "priorities must all be unique"
        for entry in cfg:
            p = entry["priority"]
            assert 1 <= p <= 400, f"Rule {entry['id']}: priority={p} out of [1,400]"

    def test_routing_tier_valid(self):
        for entry in _load_output():
            assert entry["routing_tier"] in ("alpha", "beta", "gamma"), \
                f"Rule {entry['id']}: invalid routing_tier={entry['routing_tier']}"

    def test_all_rule_ids_present(self):
        rules_map = _rules_map()
        cfg_ids   = {e["id"] for e in _load_output()}
        assert cfg_ids == set(rules_map.keys()), \
            f"Missing rule IDs: {set(rules_map.keys()) - cfg_ids}"


# ── Class 4: Hard Constraints ─────────────────────────────────────────────────

class TestHardConstraints:
    def test_cpu_budget(self):
        cfg_map   = _cfg_map()
        rules_map = _rules_map()
        constraints = _load("constraints.json")
        total_cpu = sum(rules_map[rid]["cpu_cost"]
                        for rid, e in cfg_map.items() if e["enabled"])
        assert total_cpu <= constraints["cpu_budget"], \
            f"CPU budget exceeded: {total_cpu} > {constraints['cpu_budget']}"

    def test_mem_budget(self):
        cfg_map   = _cfg_map()
        rules_map = _rules_map()
        constraints = _load("constraints.json")
        total_mem = sum(rules_map[rid]["mem_cost"]
                        for rid, e in cfg_map.items() if e["enabled"])
        assert total_mem <= constraints["mem_budget"], \
            f"Memory budget exceeded: {total_mem} > {constraints['mem_budget']}"

    def test_no_conflict_violations(self):
        cfg_map   = _cfg_map()
        conflicts = _load("conflicts.json")
        for pair in conflicts:
            a, b = pair["rule_a"], pair["rule_b"]
            assert not (cfg_map[a]["enabled"] and cfg_map[b]["enabled"]), \
                f"Conflict violation: both {a} and {b} are enabled"

    def test_compliance_minimums_met(self):
        cfg_map     = _cfg_map()
        rules_map   = _rules_map()
        constraints = _load("constraints.json")
        minimums    = constraints["compliance_minimums"]
        for cat, needed in minimums.items():
            enabled_req = sum(
                1 for rid, r in rules_map.items()
                if r["category"] == cat and r["compliance_required"]
                and cfg_map[rid]["enabled"]
            )
            assert enabled_req >= needed, \
                f"Category {cat}: only {enabled_req}/{needed} compliance rules enabled"


# ── Class 5: Score Thresholds ────────────────────────────────────────────────

class TestScoreThresholds:
    """Uses model_for_tests (stricter penalties) — build margin beyond model.py."""

    @pytest.fixture(scope="class")
    def scores(self):
        return mft.evaluate(INPUT, OUTPUT)

    def test_no_penalty(self, scores):
        assert "penalty" not in scores and "error" not in scores, \
            f"Hard constraint failed: {scores.get('penalty') or scores.get('error')}"

    def test_total_score(self, scores):
        assert scores["total_score"] >= 0.78, \
            f"total_score={scores['total_score']} < 0.78"

    def test_detection_score(self, scores):
        raw = base_model.evaluate(INPUT, OUTPUT)
        assert raw.get("detection_score", 0) >= 0.72, \
            f"detection_score={raw.get('detection_score')} < 0.72"

    def test_compliance_score(self, scores):
        raw = base_model.evaluate(INPUT, OUTPUT)
        assert raw.get("compliance_score", 0) >= 0.65, \
            f"compliance_score={raw.get('compliance_score')} < 0.65"


# ── Class 6: Anti-Shortcut ───────────────────────────────────────────────────

class TestAntiShortcut:
    """Guards against degenerate solutions that pass constraints trivially."""

    def test_threshold_param_variance(self):
        """threshold_param must reflect genuine per-rule tuning, not binary assignment."""
        values = [e["threshold_param"] for e in _load_output()]
        unique = len(set(values))
        assert unique >= 100, \
            (f"Only {unique} distinct threshold_param values across 400 rules — "
             f"solution appears template-generated rather than data-driven per rule")

    def test_multiple_routing_tiers_used(self):
        """All three routing tiers must appear in the output."""
        tiers = {e["routing_tier"] for e in _load_output()}
        assert tiers == {"alpha", "beta", "gamma"}, \
            f"Not all routing tiers used: {tiers}"

    def test_at_least_some_rules_enabled(self):
        n_enabled = sum(1 for e in _load_output() if e["enabled"])
        assert n_enabled >= 20, \
            f"Only {n_enabled} rules enabled — likely a trivially empty solution"

    def test_not_all_rules_enabled(self):
        n_enabled = sum(1 for e in _load_output() if e["enabled"])
        assert n_enabled < 400, \
            "All 400 rules enabled — this violates budget constraints and is trivially wrong"

    def test_threshold_param_noise_alignment(self):
        """Enabled rules must have threshold_param at or above each rule's noise-derived minimum."""
        cfg_map   = _cfg_map()
        rules_map = _rules_map()
        violations = sum(
            1 for rid, entry in cfg_map.items()
            if entry["enabled"] and
               entry["threshold_param"] < round(1.5 + rules_map[rid]["base_noise_rate"] * 10.0, 4)
        )
        assert violations == 0, \
            (f"{violations} enabled rules have threshold_param below the noise-adjusted minimum — "
             f"see scripts/model.py for the correct formula")

    def test_enabled_threshold_param_diversity(self):
        """Enabled rules must have genuinely diverse threshold_param values, not a uniform assignment."""
        cfg       = _load_output()
        enabled   = [e for e in cfg if e["enabled"]]
        vals      = [e["threshold_param"] for e in enabled]
        unique    = len(set(vals))
        n_enabled = len(vals)
        assert unique >= max(10, n_enabled // 2), \
            (f"Only {unique}/{n_enabled} enabled rules have distinct threshold_param values — "
             f"threshold_param must be computed per-rule, not assigned uniformly")

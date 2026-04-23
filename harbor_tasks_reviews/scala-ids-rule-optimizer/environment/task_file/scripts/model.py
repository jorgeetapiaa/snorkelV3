"""
Scoring model for scala-ids-rule-optimizer.

Implements Pattern-1 evaluation: Binary Selection with Conflict Pairs.
No ground truth is embedded here — scoring is simulation-based.

Sub-scores (each [0.0, 1.0]):
  detection_score   — fraction of risky records caught by at least one enabled rule
  ff_control        — 1.0 when effective false-failure rate < 0.005, else 0.0
  compliance_score  — fraction of categories meeting their enabled-compliance minimum
  coverage_score    — quality-adjusted coverage accounting for overlap diminishing returns
                      and routing-tier sensitivity weights

Total = weighted combination; any hard-constraint violation → 0.0.
"""

import hashlib
import json
import os

# SHA-256 of unmodified input files (generated deterministically by generate_data.py).
# Any runtime modification to input files causes evaluate() to return score 0.
_INPUT_HASHES = {
    "rules.json":       "78a750e1ab67d99729515595871e8d4d1852b9b9f90f0d69e90d69278f9e6d28",
    "records.json":     "7ee693e64d9b76dff1f33a936f4e482a2318ad085d98eeb5161ed111ce0b36ef",
    "conflicts.json":   "cd8922bb35b621560a9a810ab58eef796a805ebbef709704010757b783848dd5",
    "groups.json":      "ec71d3d104bb188e301bd19b88f5c6e17165060a9f58b6497d013cc9233e1f8a",
    "constraints.json": "42e0a829f231e812b16c49ed475acc1f9717179e6f7d9981f9ab0fd1edd24144",
}


# ── helpers ─────────────────────────────────────────────────────────────────

def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _load(input_dir, fname):
    with open(os.path.join(input_dir, fname)) as f:
        return json.load(f)


def _load_output(output_dir):
    path = os.path.join(output_dir, "rule_config.json")
    if not os.path.exists(path):
        return None, "output_data/rule_config.json not found"
    try:
        with open(path) as f:
            cfg = json.load(f)
    except json.JSONDecodeError as e:
        return None, f"rule_config.json is not valid JSON: {e}"
    return cfg, None


# ── schema validation ────────────────────────────────────────────────────────

def _validate_schema(cfg, rule_ids):
    if not isinstance(cfg, list):
        return "rule_config.json must be a JSON array"
    ids_in = {e.get("id") for e in cfg}
    if ids_in != rule_ids:
        missing = rule_ids - ids_in
        extra   = ids_in - rule_ids
        return (f"rule IDs mismatch — missing {len(missing)}, "
                f"extra {len(extra)}: sample={list(missing)[:3]}")

    priorities_seen = set()
    for entry in cfg:
        rid = entry.get("id", "?")
        if not isinstance(entry.get("enabled"), bool):
            return f"rule {rid}: 'enabled' must be a boolean"
        tp = entry.get("threshold_param")
        if not isinstance(tp, (int, float)) or not (0.5 <= tp <= 2.0):
            return f"rule {rid}: threshold_param must be float in [0.5, 2.0], got {tp}"
        prio = entry.get("priority")
        if not isinstance(prio, int) or not (1 <= prio <= 400):
            return f"rule {rid}: priority must be int in [1, 400], got {prio}"
        if prio in priorities_seen:
            return f"rule {rid}: priority {prio} is not unique"
        priorities_seen.add(prio)
        tier = entry.get("routing_tier")
        if tier not in ("alpha", "beta", "gamma"):
            return f"rule {rid}: routing_tier must be alpha/beta/gamma, got {tier}"
    return None


# ── hard constraint checks ───────────────────────────────────────────────────

def _check_budget(cfg_map, rules_map, constraints):
    cpu = sum(rules_map[e["id"]]["cpu_cost"] for e in cfg_map.values() if e["enabled"])
    mem = sum(rules_map[e["id"]]["mem_cost"] for e in cfg_map.values() if e["enabled"])
    if cpu > constraints["cpu_budget"]:
        return f"CPU budget exceeded: {cpu} > {constraints['cpu_budget']}"
    if mem > constraints["mem_budget"]:
        return f"Memory budget exceeded: {mem} > {constraints['mem_budget']}"
    return None


def _check_conflicts(cfg_map, conflicts):
    for pair in conflicts:
        a, b = pair["rule_a"], pair["rule_b"]
        if cfg_map[a]["enabled"] and cfg_map[b]["enabled"]:
            return f"Conflict violated: both {a} and {b} are enabled"
    return None


# ── scoring ──────────────────────────────────────────────────────────────────

def _score_detection(cfg_map, rules_map, records):
    enabled = {rid for rid, e in cfg_map.items() if e["enabled"]}
    enabled_rules = [rules_map[rid] for rid in enabled]

    risky_total = sum(1 for r in records if r["is_risky"])
    if risky_total == 0:
        return 1.0

    caught = 0
    for rec in records:
        if not rec["is_risky"]:
            continue
        feature_score = sum(rec["features"]) / len(rec["features"])
        for rule in enabled_rules:
            if feature_score >= rule["detection_threshold"]:
                caught += 1
                break

    return caught / risky_total


def _score_ff_control(cfg_map, rules_map, records):
    n_safe = sum(1 for r in records if not r["is_risky"])
    if n_safe == 0:
        return 1.0

    total_false_failures = 0.0
    for entry in cfg_map.values():
        if not entry["enabled"]:
            continue
        rule = rules_map[entry["id"]]
        tp   = entry["threshold_param"]
        # Each rule has a noise-adjusted minimum threshold; threshold_param must
        # meet or exceed it to suppress false failures from that rule.
        min_tp    = 1.5 + rule["base_noise_rate"] * 10.0
        eff_noise = rule["base_noise_rate"] * max(0.0, min_tp - tp)
        total_false_failures += eff_noise * n_safe

    effective_rate = total_false_failures / n_safe
    # Must be < 0.005 to score 1.0; above that scores 0.0 (hard gate)
    return 1.0 if effective_rate < 0.005 else 0.0


def _score_compliance(cfg_map, rules_map, constraints):
    minimums   = constraints["compliance_minimums"]
    categories = list(minimums.keys())
    met        = 0

    for cat in categories:
        required = [rid for rid, r in rules_map.items()
                    if r["category"] == cat and r["compliance_required"]]
        enabled_req = sum(1 for rid in required if cfg_map[rid]["enabled"])
        if enabled_req >= minimums[cat]:
            met += 1

    return met / len(categories)


def _score_coverage(cfg_map, rules_map, groups):
    """Overlap-group-adjusted coverage with routing-tier sensitivity weights."""
    TIER_MULT     = [1.00, 0.50, 0.20, 0.05]
    TIER_COV_MULT = {"alpha": 1.00, "beta": 0.80, "gamma": 0.55}

    earned = 0.0

    for group in groups:
        grp_rules = group["rule_ids"]
        # collect (effective_value, severity, routing_tier) for enabled rules
        enabled_in_grp = [
            (rules_map[rid]["severity"] * TIER_COV_MULT[cfg_map[rid]["routing_tier"]],
             rules_map[rid]["severity"],
             cfg_map[rid]["routing_tier"])
            for rid in grp_rules if cfg_map[rid]["enabled"]
        ]
        # sort by effective value descending so best-tier rules rank first
        enabled_in_grp.sort(reverse=True)
        for rank, (eff_val, sev, tier) in enumerate(enabled_in_grp):
            overlap_mult = TIER_MULT[min(rank, len(TIER_MULT) - 1)]
            earned += sev * TIER_COV_MULT[tier] * overlap_mult

    # ungrouped rules contribute with tier sensitivity weight
    grouped_ids = {rid for g in groups for rid in g["rule_ids"]}
    for rid, entry in cfg_map.items():
        if entry["enabled"] and rid not in grouped_ids:
            sev  = rules_map[rid]["severity"]
            tier = entry["routing_tier"]
            earned += sev * TIER_COV_MULT[tier]

    max_possible = sum(r["severity"] for r in rules_map.values())
    if max_possible == 0:
        return 0.0
    return min(1.0, earned / max_possible)


# ── public API ───────────────────────────────────────────────────────────────

def evaluate(input_dir, output_dir):
    """
    Evaluate output_data/rule_config.json.
    Returns a dict with total_score and sub-scores.
    Hard constraint failures return total_score = 0.0 with a 'penalty' key.
    """

    # integrity check — guards against runtime modification of input files
    for fname, expected in _INPUT_HASHES.items():
        actual = _sha256(os.path.join(input_dir, fname))
        if actual != expected:
            return {"total_score": 0.0,
                    "penalty": f"input file {fname} was modified (hash mismatch)"}

    # load inputs
    rules       = _load(input_dir, "rules.json")
    records     = _load(input_dir, "records.json")
    conflicts   = _load(input_dir, "conflicts.json")
    groups      = _load(input_dir, "groups.json")
    constraints = _load(input_dir, "constraints.json")

    rules_map = {r["id"]: r for r in rules}
    rule_ids  = set(rules_map)

    # load & validate output
    cfg, err = _load_output(output_dir)
    if err:
        return {"total_score": 0.0, "error": err}

    schema_err = _validate_schema(cfg, rule_ids)
    if schema_err:
        return {"total_score": 0.0, "penalty": schema_err}

    cfg_map = {e["id"]: e for e in cfg}

    # hard constraints
    budget_err   = _check_budget(cfg_map, rules_map, constraints)
    conflict_err = _check_conflicts(cfg_map, conflicts)
    if budget_err:
        return {"total_score": 0.0, "penalty": budget_err}
    if conflict_err:
        return {"total_score": 0.0, "penalty": conflict_err}

    # sub-scores
    s_det   = _score_detection(cfg_map, rules_map, records)
    s_ff    = _score_ff_control(cfg_map, rules_map, records)
    s_comp  = _score_compliance(cfg_map, rules_map, constraints)
    s_cov   = _score_coverage(cfg_map, rules_map, groups)

    # weighted combination — weights hidden from agent
    total = round(0.30 * s_det + 0.45 * s_ff + 0.15 * s_comp + 0.10 * s_cov, 4)

    return {
        "total_score":       total,
        "detection_score":   round(s_det,  4),
        "ff_control_score":  round(s_ff,   4),
        "compliance_score":  round(s_comp, 4),
        "coverage_score":    round(s_cov,  4),
    }

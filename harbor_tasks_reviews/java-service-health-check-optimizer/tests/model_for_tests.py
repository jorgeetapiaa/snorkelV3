#!/usr/bin/env python3
"""model_for_tests.py — wraps model.py and applies hidden scoring gates.

Not distributed to agents. Gates catch common failure patterns:

  Gate A  total check RPS < 40% of budget → severe under-utilization of the check budget,
          leaving failures undetected far longer than necessary (multiplier 0.73)
  Gate B  > 20% of mission-critical services assigned "normal" or "best_effort" →
          critical services inadequately monitored, coverage gap (multiplier 0.75)
  Gate C  > 20% of services have check_timeout_sec strictly below avg_response_time_sec →
          timeouts below average response — constant spurious failures guaranteed (multiplier 0.0)
"""

import json
import os
import sys

sys.path.insert(0, "/app/task_file/scripts")

import model as _base

_HAIRCUT = 0.87


def _load_plan_and_services(output_dir, input_dir):
    plan = _base.load_jsonl(os.path.join(output_dir, "health_check_plan.jsonl"))
    services = _base.load_jsonl(os.path.join(input_dir, "services.jsonl"))
    cfg = _base.load_json(os.path.join(input_dir, "cluster_config.json"))
    return plan, services, cfg


def _gate_a_budget_utilization(plan, cfg):
    """Gate A: total check RPS must be at least 40% of the budget.

    A well-optimized plan uses most of the check budget to achieve fast detection.
    Plans that leave > 60% of the budget unused sacrifice significant detection speed.
    Trigger: total_rps < 0.40 * max_check_rps
    Multiplier when triggered: 0.73
    """
    max_rps = cfg["max_check_rps"]
    total_rps = sum(1.0 / e["check_interval_sec"] for e in plan)
    threshold = 0.40 * max_rps
    if total_rps < threshold:
        return 0.73
    return 1.0


def _gate_b_critical_coverage(plan, services):
    """Gate B: mission-critical services must get adequate health class coverage.

    More than 20% of mission-critical services assigned 'normal' or 'best_effort'
    indicates a fundamental coverage gap for the most important services.
    Trigger: fraction of mission_critical with health_class in {'normal','best_effort'} > 0.20
    Multiplier when triggered: 0.75
    """
    plan_map = {e["service_id"]: e for e in plan}
    mc_svcs = [s for s in services if s["is_mission_critical"]]
    if not mc_svcs:
        return 1.0
    under_covered = sum(
        1 for s in mc_svcs
        if plan_map.get(s["service_id"], {}).get("health_class", "") in ("normal", "best_effort")
    )
    fraction = under_covered / len(mc_svcs)
    if fraction > 0.20:
        return 0.75
    return 1.0


def _gate_c_timeout_below_response(plan, services):
    """Gate C: check_timeout_sec must not be below avg_response_time (fatal).

    If more than 20% of services have check_timeout_sec strictly below their
    average response time in seconds, the health checks will generate constant
    spurious failures — a dangerous misconfiguration.
    Trigger: fraction with timeout_sec < avg_response_sec > 0.20
    Multiplier when triggered: 0.0 (fatal)
    """
    plan_map = {e["service_id"]: e for e in plan}
    violations = 0
    for svc in services:
        avg_sec = svc["avg_response_time_ms"] / 1000.0
        timeout = plan_map.get(svc["service_id"], {}).get("check_timeout_sec", 9999)
        if timeout < avg_sec:
            violations += 1
    fraction = violations / len(services)
    if fraction > 0.20:
        return 0.0
    return 1.0


def evaluate(input_dir, output_dir):
    """Apply HAIRCUT and gates on top of base model.py evaluate."""
    base_result = _base.evaluate(input_dir, output_dir)
    if base_result.get("total_score", 0) == 0.0:
        return base_result

    try:
        plan, services, cfg = _load_plan_and_services(output_dir, input_dir)
    except Exception as e:
        return {"total_score": 0.0, "error": str(e)}

    gate_a = _gate_a_budget_utilization(plan, cfg)
    gate_b = _gate_b_critical_coverage(plan, services)
    gate_c = _gate_c_timeout_below_response(plan, services)

    raw = base_result["total_score"]
    adjusted = raw * _HAIRCUT * gate_a * gate_b * gate_c
    adjusted = round(min(1.0, adjusted), 4)

    result = dict(base_result)
    result["total_score"] = adjusted
    result["haircut"] = _HAIRCUT
    if gate_a < 1.0:
        result["gate_a_penalty"] = gate_a
    if gate_b < 1.0:
        result["gate_b_penalty"] = gate_b
    if gate_c < 1.0:
        result["gate_c_penalty"] = gate_c
    return result


if __name__ == "__main__":
    in_dir  = sys.argv[1] if len(sys.argv) > 1 else "/app/task_file/input_data"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "/app/task_file/output_data"
    result  = evaluate(in_dir, out_dir)
    print(json.dumps(result, indent=2))

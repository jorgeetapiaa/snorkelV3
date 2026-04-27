#!/usr/bin/env python3
"""
Scoring model for java-service-health-check-optimizer.

Evaluates a health-check policy plan across four dimensions:
  - detection_speed_score   (weight 0.40): how quickly failures are detected
  - timeout_fitness_score   (weight 0.25): how well timeouts fit service response times
  - reliability_score       (weight 0.20): false-restart prevention and coverage quality
  - coverage_score          (weight 0.15): mission-critical service monitoring coverage

Returns a dict with total_score and sub-scores.
Hard constraint violations return {"total_score": 0.0, "penalty": "<reason>"}.
"""

import json
import math
import os
import sys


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


# ── Hard constraint checker ────────────────────────────────────────────────────

def check_hard_constraints(plan, services_by_id, cfg):
    valid_classes = set(cfg["valid_health_classes"])
    min_int = cfg["min_check_interval_sec"]
    max_int = cfg["max_check_interval_sec"]
    min_to  = cfg["min_check_timeout_sec"]
    max_to  = cfg["max_check_timeout_sec"]
    min_ft  = cfg["min_failure_threshold"]
    max_ft  = cfg["max_failure_threshold"]
    max_crit = cfg["max_critical_class_count"]
    max_rps  = cfg["max_check_rps"]

    total_check_rps = 0.0
    critical_count  = 0

    for entry in plan:
        sid = entry.get("service_id", "")
        if sid not in services_by_id:
            return False, f"Unknown service_id: {sid}"

        ci = entry.get("check_interval_sec")
        ct = entry.get("check_timeout_sec")
        ft = entry.get("failure_threshold")
        hc = entry.get("health_class")

        if not isinstance(ci, int) or not (min_int <= ci <= max_int):
            return False, f"{sid}: check_interval_sec={ci} must be int in [{min_int},{max_int}]"
        if not isinstance(ct, int) or not (min_to <= ct <= max_to):
            return False, f"{sid}: check_timeout_sec={ct} must be int in [{min_to},{max_to}]"
        if not isinstance(ft, int) or not (min_ft <= ft <= max_ft):
            return False, f"{sid}: failure_threshold={ft} must be int in [{min_ft},{max_ft}]"
        if hc not in valid_classes:
            return False, f"{sid}: health_class='{hc}' must be one of {sorted(valid_classes)}"

        total_check_rps += 1.0 / ci
        if hc == "critical":
            critical_count += 1

    if total_check_rps > max_rps * 1.02:
        return False, (
            f"Total check RPS {total_check_rps:.3f} exceeds budget {max_rps} "
            f"(sum of 1/check_interval_sec for all 280 services)"
        )
    if critical_count > max_crit:
        return False, (
            f"health_class='critical' count {critical_count} exceeds "
            f"max_critical_class_count {max_crit}"
        )
    return True, ""


# ── Sub-scorers ────────────────────────────────────────────────────────────────

def _timeout_fitness_factor(check_timeout_sec, avg_response_ms):
    """Optimal zone: timeout in [1.2, 3.0]× avg_response. Returns [0, 1]."""
    if avg_response_ms <= 0:
        return 1.0
    avg_sec = avg_response_ms / 1000.0
    if avg_sec < 0.001:
        return 1.0
    ratio = check_timeout_sec / avg_sec
    if ratio < 1.0:
        return 0.0   # timeout below avg response — constant spurious failures
    elif ratio < 1.15:
        return 0.25  # too tight for slow-path responses
    elif ratio < 1.2:
        return 0.55  # marginal
    elif ratio <= 3.0:
        return 1.0   # ideal window
    elif ratio <= 8.0:
        return 0.80  # slightly loose
    else:
        return 0.55  # very loose; slow failure detection for fast services


def _service_importance(svc):
    """Composite importance in [0, ~1]."""
    crit_bonus     = 2.0 if svc["is_mission_critical"] else 0.0
    traffic_score  = math.log1p(svc["traffic_volume_rps"]) / math.log1p(500.0)
    downstream_sc  = min(1.0, svc["downstream_services_count"] / 15.0)
    return (crit_bonus + traffic_score + downstream_sc * 0.5) / 3.5


def _detection_speed_factor(check_interval_sec):
    """Shorter intervals → faster failure detection. Returns [0, 1]."""
    if check_interval_sec <= 10:
        return 1.0
    elif check_interval_sec <= 20:
        return 0.85
    elif check_interval_sec <= 30:
        return 0.68
    elif check_interval_sec <= 60:
        return 0.45
    elif check_interval_sec <= 120:
        return 0.25
    else:
        return 0.10


def _reliability_factor(failure_threshold, restart_cost, failure_rate_pct, health_class):
    """Higher threshold + quality class → fewer false restarts. Returns [0, 1]."""
    threshold_score = (failure_threshold - 1) / 9.0  # [0, 1]
    cost_benefit    = min(1.0, restart_cost / 10.0)

    # Class quality: higher monitoring class = better reliability signal
    class_quality = {
        "critical":    1.0,
        "important":   0.82,
        "normal":      0.62,
        "best_effort": 0.40,
    }
    class_score = class_quality.get(health_class, 0.5)

    rate_norm          = min(1.0, failure_rate_pct / 25.0)
    threshold_adequacy = min(1.0, threshold_score + rate_norm * 0.3)

    return 0.35 * threshold_adequacy * cost_benefit + 0.65 * class_score


# ── Main evaluate function ─────────────────────────────────────────────────────

def evaluate(input_dir, output_dir):
    try:
        services = load_jsonl(os.path.join(input_dir, "services.jsonl"))
        cfg      = load_json(os.path.join(input_dir, "cluster_config.json"))
        plan     = load_jsonl(os.path.join(output_dir, "health_check_plan.jsonl"))
        _summary = load_json(os.path.join(output_dir, "cluster_summary.json"))
    except (OSError, json.JSONDecodeError) as e:
        return {"total_score": 0.0, "error": str(e)}

    services_by_id = {s["service_id"]: s for s in services}

    if len(plan) != len(services):
        return {
            "total_score": 0.0,
            "penalty": f"Expected {len(services)} entries, got {len(plan)}",
        }

    plan_map = {}
    for entry in plan:
        sid = entry.get("service_id")
        if not sid:
            return {"total_score": 0.0, "penalty": "entry missing service_id"}
        if sid in plan_map:
            return {"total_score": 0.0, "penalty": f"Duplicate service_id: {sid}"}
        plan_map[sid] = entry

    missing = set(services_by_id) - set(plan_map)
    if missing:
        return {"total_score": 0.0, "penalty": f"Missing services: {list(missing)[:5]}"}

    ok, err = check_hard_constraints(plan, services_by_id, cfg)
    if not ok:
        return {"total_score": 0.0, "penalty": err}

    # ── detection_speed_score ────────────────────────────────────────────────
    det_scores = []
    for svc in services:
        entry      = plan_map[svc["service_id"]]
        importance = _service_importance(svc)
        speed      = _detection_speed_factor(entry["check_interval_sec"])
        det_scores.append(speed * (0.35 + 0.65 * importance))
    # calibration: raw average of ~0.58 for good solution → normalize to [0,1]
    detection_speed_score = min(1.0, sum(det_scores) / len(det_scores) / 0.58)

    # ── timeout_fitness_score ────────────────────────────────────────────────
    tfit_scores = []
    for svc in services:
        entry = plan_map[svc["service_id"]]
        tfit_scores.append(
            _timeout_fitness_factor(entry["check_timeout_sec"], svc["avg_response_time_ms"])
        )
    timeout_fitness_score = sum(tfit_scores) / len(tfit_scores)

    # ── reliability_score ────────────────────────────────────────────────────
    rel_scores = []
    for svc in services:
        entry = plan_map[svc["service_id"]]
        rel_scores.append(
            _reliability_factor(
                entry["failure_threshold"],
                svc["restart_cost_score"],
                svc["failure_rate_percent"],
                entry["health_class"],
            )
        )
    reliability_score = sum(rel_scores) / len(rel_scores)

    # ── coverage_score ────────────────────────────────────────────────────────
    critical_svcs = [s for s in services if s["is_mission_critical"]]
    if critical_svcs:
        well_covered = sum(
            1 for s in critical_svcs
            if plan_map[s["service_id"]]["health_class"] in ("critical", "important")
        )
        coverage_score = well_covered / len(critical_svcs)
    else:
        coverage_score = 1.0

    # ── Total ─────────────────────────────────────────────────────────────────
    total_score = (
        0.40 * detection_speed_score
        + 0.25 * timeout_fitness_score
        + 0.20 * reliability_score
        + 0.15 * coverage_score
    )
    total_score = round(min(1.0, total_score), 4)

    return {
        "total_score":           total_score,
        "detection_speed_score": round(detection_speed_score, 4),
        "timeout_fitness_score": round(timeout_fitness_score, 4),
        "reliability_score":     round(reliability_score, 4),
        "coverage_score":        round(coverage_score, 4),
    }


if __name__ == "__main__":
    in_dir  = sys.argv[1] if len(sys.argv) > 1 else "/app/task_file/input_data"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "/app/task_file/output_data"
    result  = evaluate(in_dir, out_dir)
    print(json.dumps(result, indent=2))
    if result.get("total_score", 0) < 0.72:
        sys.exit(1)

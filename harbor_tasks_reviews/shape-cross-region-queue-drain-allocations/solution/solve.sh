#!/usr/bin/env bash
set -euo pipefail

if [ -d "/app/task_file" ]; then
    TASK_DIR="/app/task_file"
else
    ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
    TASK_DIR="$ROOT_DIR/environment/task_file"
fi
INPUT_DIR="$TASK_DIR/input_data"
OUTPUT_DIR="$TASK_DIR/output_data"
PLAN_PATH="$OUTPUT_DIR/drain_plan.json"
MODEL_PATH="$TASK_DIR/scripts/model.py"

mkdir -p "$OUTPUT_DIR"

TASK_DIR="$TASK_DIR" python3 - <<'PY'
import importlib.util
import json
import os
from copy import deepcopy
from pathlib import Path


TASK_DIR = Path(os.environ["TASK_DIR"])
INPUT_DIR = TASK_DIR / "input_data"
OUTPUT_DIR = TASK_DIR / "output_data"
PLAN_PATH = OUTPUT_DIR / "drain_plan.json"
MODEL_PATH = TASK_DIR / "scripts" / "model.py"


spec = importlib.util.spec_from_file_location("model", MODEL_PATH)
model = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(model)

items, scenarios, limits = model.load_inputs(INPUT_DIR)
item_idx = {item["item_id"]: item for item in items}
regions = sorted({item["region"] for item in items})
families = sorted({item["queue_family"] for item in items})
risks = sorted({item["risk_class"] for item in items})


avg_region_pressure = {
    region: sum(s["region_pressure"][region] for s in scenarios) / len(scenarios)
    for region in regions
}
avg_family_pressure = {
    family: sum(s["family_pressure"][family] for s in scenarios) / len(scenarios)
    for family in families
}
avg_risk_pressure = {
    risk: sum(s["risk_pressure"][risk] for s in scenarios) / len(scenarios)
    for risk in risks
}
avg_workload_pressure = {}
for item in items:
    profile = item["workload_profile"]
    if profile not in avg_workload_pressure:
        avg_workload_pressure[profile] = sum(
            s["workload_pressure"][profile] for s in scenarios
        ) / len(scenarios)


ALLOCATION_CHOICES = [0.31, 0.37, 0.43, 0.49, 0.55, 0.61, 0.67]


def heuristic_params(item):
    alloc = min(
        0.67,
        max(
            0.31,
            round((item["sweet_spot"] * 0.64 + item["plateau_center"] * 0.36) / 0.02) * 0.02,
        ),
    )
    priority = max(1, min(5, item["priority_bias"] + (1 if item["risk_class"] == "strict" else 0)))
    replication = max(1, min(4, item["preferred_replication"]))
    return alloc, priority, replication


def baseline_params(item):
    priority = 2 if item["risk_class"] in {"strict", "guarded"} else 1
    replication = 2 if item["workload_profile"] in {"interactive", "fanout"} else 1
    return 0.31, priority, replication


def heuristic_score(item):
    alloc, priority, replication = heuristic_params(item)
    cost = (
        alloc * item["allocation_cost"] * 0.60
        + replication * item["replication_cost"] * 0.84
        + priority * item["control_cost"] * 0.74
    )
    benefit = (
        item["base_resilience_gain"] * 2.6
        + item["base_latency_relief"] * 1.6
        + item["handoff_affinity"] * 0.92
        + avg_region_pressure[item["region"]] * 1.4
        + avg_family_pressure[item["queue_family"]] * 1.6
        + avg_risk_pressure[item["risk_class"]] * 1.2
        + avg_workload_pressure[item["workload_profile"]] * 1.05
        + item["locality_gain"] * 0.6
        + item["tail_resilience"] * 0.58
    )
    penalty = (
        item["fragility"] * 0.48
        + item["waste_sensitivity"] * 0.42
        + item["saturation_sensitivity"] * 0.52
    )
    return benefit - penalty - cost * 0.08


sorted_items = sorted(items, key=heuristic_score, reverse=True)


def make_blank():
    return {
        item["item_id"]: {
            "item_id": item["item_id"],
            "allocation_fraction": 0.0,
            "priority_tier": 0,
            "replication_factor": 0,
            "enabled": False,
        }
        for item in items
    }


def usage_of(plan_map):
    enabled = [entry for entry in plan_map.values() if entry["enabled"]]
    alloc = sum(entry["allocation_fraction"] * item_idx[entry["item_id"]]["allocation_cost"] for entry in enabled)
    repl = sum(entry["replication_factor"] * item_idx[entry["item_id"]]["replication_cost"] for entry in enabled)
    ctrl = sum(entry["priority_tier"] * item_idx[entry["item_id"]]["control_cost"] for entry in enabled)
    return alloc, repl, ctrl


def can_enable(plan_map, item, alloc, priority, replication):
    trial = deepcopy(plan_map[item["item_id"]])
    trial.update(
        {
            "enabled": True,
            "allocation_fraction": alloc,
            "priority_tier": priority,
            "replication_factor": replication,
        }
    )
    current = plan_map[item["item_id"]]
    alloc_used, repl_used, ctrl_used = usage_of(plan_map)
    if current["enabled"]:
        alloc_used -= current["allocation_fraction"] * item["allocation_cost"]
        repl_used -= current["replication_factor"] * item["replication_cost"]
        ctrl_used -= current["priority_tier"] * item["control_cost"]
    alloc_used += trial["allocation_fraction"] * item["allocation_cost"]
    repl_used += trial["replication_factor"] * item["replication_cost"]
    ctrl_used += trial["priority_tier"] * item["control_cost"]
    if alloc_used > limits["budgets"]["allocation_budget"] + 1e-9:
        return False
    if repl_used > limits["budgets"]["replication_budget"] + 1e-9:
        return False
    if ctrl_used > limits["budgets"]["control_budget"] + 1e-9:
        return False
    ring_count = sum(
        1
        for entry in plan_map.values()
        if entry["enabled"] and item_idx[entry["item_id"]]["ownership_ring"] == item["ownership_ring"]
    )
    if not current["enabled"]:
        ring_count += 1
    if ring_count > limits["ring_caps"][item["ownership_ring"]]:
        return False
    return True


plan_map = make_blank()


def enable(item, alloc=None, priority=None, replication=None):
    alloc = alloc if alloc is not None else heuristic_params(item)[0]
    priority = priority if priority is not None else heuristic_params(item)[1]
    replication = replication if replication is not None else heuristic_params(item)[2]
    if can_enable(plan_map, item, alloc, priority, replication):
        plan_map[item["item_id"]].update(
            {
                "enabled": True,
                "allocation_fraction": alloc,
                "priority_tier": priority,
                "replication_factor": replication,
            }
        )
        return True
    return False


for region, minimum in limits["region_minimums"].items():
    chosen = 0
    for item in [candidate for candidate in sorted_items if candidate["region"] == region]:
        alloc, priority, replication = baseline_params(item)
        if enable(item, alloc, priority, replication):
            chosen += 1
        if chosen >= minimum:
            break

for family, minimum in limits["family_minimums"].items():
    current = sum(
        1
        for entry in plan_map.values()
        if entry["enabled"] and item_idx[entry["item_id"]]["queue_family"] == family
    )
    for item in [candidate for candidate in sorted_items if candidate["queue_family"] == family]:
        if current >= minimum:
            break
        alloc, priority, replication = baseline_params(item)
        if enable(item, alloc, priority, replication):
            current += 1

for risk, minimum in limits["risk_minimums"].items():
    current = sum(
        1
        for entry in plan_map.values()
        if entry["enabled"] and item_idx[entry["item_id"]]["risk_class"] == risk
    )
    for item in [candidate for candidate in sorted_items if candidate["risk_class"] == risk]:
        if current >= minimum:
            break
        alloc, priority, replication = baseline_params(item)
        if risk == "strict":
            priority = max(priority, 4)
            replication = max(replication, 3)
        if enable(item, alloc, priority, replication):
            current += 1

coverage_need = limits["high_priority_replication_minimum"]
current_hi = sum(
    1
    for entry in plan_map.values()
    if entry["enabled"] and entry["priority_tier"] >= 4 and entry["replication_factor"] >= 2
)
for item in sorted_items:
    if current_hi >= coverage_need:
        break
    alloc, priority, replication = heuristic_params(item)
    priority = max(priority, 4)
    replication = max(replication, 2)
    if plan_map[item["item_id"]]["enabled"]:
        entry = plan_map[item["item_id"]]
        if can_enable(
            plan_map,
            item,
            entry["allocation_fraction"],
            max(entry["priority_tier"], priority),
            max(entry["replication_factor"], replication),
        ):
            entry["priority_tier"] = max(entry["priority_tier"], priority)
            entry["replication_factor"] = max(entry["replication_factor"], replication)
    elif enable(item, alloc, priority, replication):
        pass
    current_hi = sum(
        1
        for entry in plan_map.values()
        if entry["enabled"] and entry["priority_tier"] >= 4 and entry["replication_factor"] >= 2
    )

for item in sorted_items:
    if sum(1 for entry in plan_map.values() if entry["enabled"]) >= 108:
        break
    enable(item)


def current_counts():
    enabled_entries = [entry for entry in plan_map.values() if entry["enabled"]]
    return {
        "enabled": len(enabled_entries),
        "regions": {
            region: sum(1 for entry in enabled_entries if item_idx[entry["item_id"]]["region"] == region)
            for region in regions
        },
        "families": {
            family: sum(1 for entry in enabled_entries if item_idx[entry["item_id"]]["queue_family"] == family)
            for family in families
        },
        "risks": {
            risk: sum(1 for entry in enabled_entries if item_idx[entry["item_id"]]["risk_class"] == risk)
            for risk in risks
        },
        "high_priority": sum(
            1
            for entry in enabled_entries
            if entry["priority_tier"] >= 4 and entry["replication_factor"] >= 2
        ),
    }


for _ in range(6):
    counts = current_counts()
    changed = False
    for region, minimum in limits["region_minimums"].items():
        while counts["regions"][region] < minimum:
            for item in [
                candidate for candidate in sorted_items
                if candidate["region"] == region and not plan_map[candidate["item_id"]]["enabled"]
            ]:
                alloc, priority, replication = baseline_params(item)
                if enable(item, alloc, priority, replication):
                    changed = True
                    counts = current_counts()
                    break
            else:
                break
    for family, minimum in limits["family_minimums"].items():
        while counts["families"][family] < minimum:
            for item in [
                candidate for candidate in sorted_items
                if candidate["queue_family"] == family and not plan_map[candidate["item_id"]]["enabled"]
            ]:
                alloc, priority, replication = baseline_params(item)
                if enable(item, alloc, priority, replication):
                    changed = True
                    counts = current_counts()
                    break
            else:
                break
    for risk, minimum in limits["risk_minimums"].items():
        while counts["risks"][risk] < minimum:
            for item in [
                candidate for candidate in sorted_items
                if candidate["risk_class"] == risk and not plan_map[candidate["item_id"]]["enabled"]
            ]:
                alloc, priority, replication = baseline_params(item)
                if risk == "strict":
                    priority = max(priority, 4)
                    replication = max(replication, 3)
                if enable(item, alloc, priority, replication):
                    changed = True
                    counts = current_counts()
                    break
            else:
                break
    while counts["enabled"] < limits["enabled_bounds"]["min"]:
        for item in sorted_items:
            if plan_map[item["item_id"]]["enabled"]:
                continue
            alloc, priority, replication = baseline_params(item)
            if enable(item, alloc, priority, replication):
                changed = True
                counts = current_counts()
                break
        else:
            break
    if counts["high_priority"] < limits["high_priority_replication_minimum"]:
        for item in sorted_items:
            if counts["high_priority"] >= limits["high_priority_replication_minimum"]:
                break
            if plan_map[item["item_id"]]["enabled"]:
                entry = plan_map[item["item_id"]]
                if can_enable(
                    plan_map,
                    item,
                    entry["allocation_fraction"],
                    max(entry["priority_tier"], 4),
                    max(entry["replication_factor"], 2),
                ):
                    entry["priority_tier"] = max(entry["priority_tier"], 4)
                    entry["replication_factor"] = max(entry["replication_factor"], 2)
                    changed = True
                    counts = current_counts()
            else:
                alloc, priority, replication = baseline_params(item)
                if enable(item, alloc, max(priority, 4), max(replication, 2)):
                    changed = True
                    counts = current_counts()
    if not changed:
        break


def removable(item_id):
    entry = plan_map[item_id]
    if not entry["enabled"]:
        return False
    item = item_idx[item_id]
    counts = current_counts()
    if counts["regions"][item["region"]] <= limits["region_minimums"][item["region"]]:
        return False
    if counts["families"][item["queue_family"]] <= limits["family_minimums"][item["queue_family"]]:
        return False
    if counts["risks"][item["risk_class"]] <= limits["risk_minimums"][item["risk_class"]]:
        return False
    if (
        entry["priority_tier"] >= 4
        and entry["replication_factor"] >= 2
        and counts["high_priority"] <= limits["high_priority_replication_minimum"]
    ):
        return False
    return True


def swap_in(candidate, alloc, priority, replication):
    best_remove = None
    best_value = None
    for item_id, entry in plan_map.items():
        if not removable(item_id):
            continue
        existing = item_idx[item_id]
        value = heuristic_score(existing)
        if existing["queue_family"] == candidate["queue_family"]:
            value += 1.2
        if existing["risk_class"] == candidate["risk_class"]:
            value += 1.0
        if existing["region"] == candidate["region"]:
            value += 0.8
        if best_value is None or value < best_value:
            best_value = value
            best_remove = item_id
    if best_remove is None:
        return False
    snapshot_remove = deepcopy(plan_map[best_remove])
    snapshot_add = deepcopy(plan_map[candidate["item_id"]])
    plan_map[best_remove] = {
        "item_id": best_remove,
        "allocation_fraction": 0.0,
        "priority_tier": 0,
        "replication_factor": 0,
        "enabled": False,
    }
    if enable(candidate, alloc, priority, replication):
        return True
    plan_map[best_remove] = snapshot_remove
    plan_map[candidate["item_id"]] = snapshot_add
    return False


for _ in range(8):
    counts = current_counts()
    changed = False
    for family, minimum in limits["family_minimums"].items():
        while counts["families"][family] < minimum:
            candidates = [
                candidate for candidate in sorted_items
                if candidate["queue_family"] == family and not plan_map[candidate["item_id"]]["enabled"]
            ]
            for item in candidates:
                alloc, priority, replication = baseline_params(item)
                if enable(item, alloc, priority, replication) or swap_in(item, alloc, priority, replication):
                    changed = True
                    counts = current_counts()
                    break
            else:
                break
    for risk, minimum in limits["risk_minimums"].items():
        while counts["risks"][risk] < minimum:
            candidates = [
                candidate for candidate in sorted_items
                if candidate["risk_class"] == risk and not plan_map[candidate["item_id"]]["enabled"]
            ]
            for item in candidates:
                alloc, priority, replication = baseline_params(item)
                if risk == "strict":
                    priority = max(priority, 4)
                    replication = max(replication, 3)
                if enable(item, alloc, priority, replication) or swap_in(item, alloc, priority, replication):
                    changed = True
                    counts = current_counts()
                    break
            else:
                break
    priority_one_need = limits["priority_minimums"]["1"]
    if sum(1 for entry in plan_map.values() if entry["enabled"] and entry["priority_tier"] == 1) < priority_one_need:
        for item_id, entry in plan_map.items():
            if not entry["enabled"] or entry["priority_tier"] == 1:
                continue
            counts = current_counts()
            if (
                entry["priority_tier"] >= 4
                and entry["replication_factor"] >= 2
                and counts["high_priority"] <= limits["high_priority_replication_minimum"]
            ):
                continue
            entry["priority_tier"] = 1
            changed = True
            if sum(1 for e in plan_map.values() if e["enabled"] and e["priority_tier"] == 1) >= priority_one_need:
                break
    if not changed:
        break


def materialize(plan_map):
    ordered = [plan_map[item["item_id"]] for item in items]
    alloc_used, repl_used, ctrl_used = usage_of(plan_map)
    return {
        "items": ordered,
        "summary": {
            "enabled_count": sum(1 for entry in ordered if entry["enabled"]),
            "allocation_budget_used": round(alloc_used, 3),
            "replication_budget_used": round(repl_used, 3),
            "control_budget_used": round(ctrl_used, 3),
            "projected_total_score": 0.0,
        },
    }


def write_and_score(plan_map):
    plan = materialize(plan_map)
    PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    result = model.evaluate(INPUT_DIR, OUTPUT_DIR)
    if "total_score" in result:
        plan["summary"]["projected_total_score"] = result["total_score"]
        PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return result


best_map = deepcopy(plan_map)
best_result = write_and_score(best_map)
if best_result.get("error") or best_result.get("penalty") or "total_score" not in best_result:
    best_result = {"total_score": 0.0}


def try_update(item_id, alloc=None, priority=None, replication=None):
    global best_map, best_result
    trial_map = deepcopy(best_map)
    entry = trial_map[item_id]
    if not entry["enabled"]:
        return False
    if alloc is not None:
        entry["allocation_fraction"] = alloc
    if priority is not None:
        entry["priority_tier"] = priority
    if replication is not None:
        entry["replication_factor"] = replication
    ordered = [trial_map[item["item_id"]] for item in items]
    violations, _ = model.validate_constraints(items, limits, ordered)
    if violations:
        return False
    plan = materialize(trial_map)
    PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    scored = model.evaluate(INPUT_DIR, OUTPUT_DIR)
    if scored.get("error") or scored.get("penalty") or "total_score" not in scored:
        return False
    if scored["total_score"] > best_result["total_score"] + 1e-6:
        plan["summary"]["projected_total_score"] = scored["total_score"]
        PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
        best_map = trial_map
        best_result = scored
        return True
    return False


for _ in range(2):
    for item in sorted_items[:80]:
        entry = best_map[item["item_id"]]
        if not entry["enabled"]:
            continue
        for alloc in ALLOCATION_CHOICES:
            try_update(item["item_id"], alloc=alloc)
        for priority in range(1, 6):
            try_update(item["item_id"], priority=priority)
        for replication in range(1, 5):
            try_update(item["item_id"], replication=replication)

    enabled_ids = {item_id for item_id, entry in best_map.items() if entry["enabled"]}
    enabled_sorted = sorted(enabled_ids, key=lambda item_id: heuristic_score(item_idx[item_id]))
    reserve = [item for item in sorted_items if item["item_id"] not in enabled_ids][:110]
    for out_id in enabled_sorted[:10]:
        for in_item in reserve:
            trial_map = deepcopy(best_map)
            trial_map[out_id] = {
                "item_id": out_id,
                "allocation_fraction": 0.0,
                "priority_tier": 0,
                "replication_factor": 0,
                "enabled": False,
            }
            alloc, priority, replication = heuristic_params(in_item)
            trial_map[in_item["item_id"]] = {
                "item_id": in_item["item_id"],
                "allocation_fraction": alloc,
                "priority_tier": priority,
                "replication_factor": replication,
                "enabled": True,
            }
            ordered = [trial_map[item["item_id"]] for item in items]
            violations, _ = model.validate_constraints(items, limits, ordered)
            if violations:
                continue
            plan = materialize(trial_map)
            PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
            scored = model.evaluate(INPUT_DIR, OUTPUT_DIR)
            if scored.get("error") or scored.get("penalty") or "total_score" not in scored:
                continue
            if scored["total_score"] > best_result["total_score"] + 1e-6:
                plan["summary"]["projected_total_score"] = scored["total_score"]
                PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
                best_map = trial_map
                best_result = scored
                break

final_plan = materialize(best_map)
final_plan["summary"]["projected_total_score"] = best_result["total_score"]
PLAN_PATH.write_text(json.dumps(final_plan, indent=2), encoding="utf-8")
print(json.dumps(best_result, indent=2))

if best_result.get("error") or best_result.get("penalty") or best_result["total_score"] < 0.79:
    raise SystemExit("oracle score target not met")
PY

TASK_DIR="$TASK_DIR" python3 - <<'PY'
import importlib.util
import json
import os
from pathlib import Path

task_dir = Path(os.environ["TASK_DIR"])
model_path = task_dir / "scripts" / "model.py"
spec = importlib.util.spec_from_file_location("model", model_path)
model = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(model)
result = model.evaluate(task_dir / "input_data", task_dir / "output_data")
print(json.dumps(result, indent=2))
if result.get("error") or result.get("penalty"):
    raise SystemExit("final evaluator validation failed")

test_model_path = Path("/tests/model_for_tests.py")
if not test_model_path.exists():
    test_model_path = task_dir.parent.parent / "tests" / "model_for_tests.py"
if test_model_path.exists():
    test_spec = importlib.util.spec_from_file_location("test_model", test_model_path)
    test_model = importlib.util.module_from_spec(test_spec)
    assert test_spec.loader is not None
    test_spec.loader.exec_module(test_model)
    strict_result = test_model.evaluate(task_dir / "input_data", task_dir / "output_data")
    print(json.dumps(strict_result, indent=2))
    if strict_result.get("error") or strict_result.get("penalty") or strict_result["total_score"] < 0.74:
        raise SystemExit("strict evaluator score target not met")
PY

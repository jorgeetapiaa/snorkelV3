import json
import math
from collections import Counter, defaultdict
from pathlib import Path


INPUT_DIR = Path("/app/task_file/input_data")
OUTPUT_DIR = Path("/app/task_file/output_data")


def _read_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_inputs(input_dir: str | Path = INPUT_DIR):
    base = Path(input_dir)
    items = _read_json(base / "queue_shards.json")
    scenarios = _read_json(base / "incident_replays.json")
    limits = _read_json(base / "drain_limits.json")
    return items, scenarios, limits


def load_plan(output_dir: str | Path = OUTPUT_DIR):
    plan_path = Path(output_dir) / "drain_plan.json"
    if not plan_path.exists():
        return None, {"error": f"missing output file: {plan_path}"}
    try:
        return _read_json(plan_path), None
    except json.JSONDecodeError as exc:
        return None, {"error": f"invalid json: {exc}"}


def validate_plan_structure(plan):
    if not isinstance(plan, dict):
        return ["drain plan must be a JSON object"]
    if "items" not in plan or "summary" not in plan:
        return ["drain plan requires items and summary"]
    if not isinstance(plan["items"], list):
        return ["items must be a list"]
    if not isinstance(plan["summary"], dict):
        return ["summary must be an object"]
    required = {"item_id", "allocation_fraction", "priority_tier", "replication_factor", "enabled"}
    errors = []
    for idx, entry in enumerate(plan["items"]):
        if not isinstance(entry, dict):
            errors.append(f"item entry {idx} must be an object")
            continue
        missing = required - set(entry)
        if missing:
            errors.append(f"item entry {idx} missing fields: {sorted(missing)}")
    return errors


def validate_constraints(items, limits, plan_entries):
    item_idx = {item["item_id"]: item for item in items}
    errors = []
    seen = set()
    enabled = []
    region_counts = Counter()
    family_counts = Counter()
    risk_counts = Counter()
    ring_counts = Counter()
    priority_counts = Counter()
    allocation_cost = 0.0
    replication_cost = 0.0
    control_cost = 0.0

    for entry in plan_entries:
        item_id = entry["item_id"]
        if item_id in seen:
            errors.append(f"duplicate item: {item_id}")
            continue
        seen.add(item_id)
        if item_id not in item_idx:
            errors.append(f"unknown item: {item_id}")
            continue

        enabled_flag = entry["enabled"]
        allocation = entry["allocation_fraction"]
        priority = entry["priority_tier"]
        replication = entry["replication_factor"]
        if not isinstance(enabled_flag, bool):
            errors.append(f"enabled must be bool for {item_id}")
            continue
        if not isinstance(allocation, (int, float)):
            errors.append(f"allocation_fraction must be numeric for {item_id}")
            continue
        if not isinstance(priority, int):
            errors.append(f"priority_tier must be int for {item_id}")
            continue
        if not isinstance(replication, int):
            errors.append(f"replication_factor must be int for {item_id}")
            continue

        item = item_idx[item_id]
        if enabled_flag:
            lo, hi = limits["allocation_bounds"]
            if allocation < lo or allocation > hi:
                errors.append(f"allocation out of range for {item_id}")
            if priority < limits["priority_bounds"][0] or priority > limits["priority_bounds"][1]:
                errors.append(f"priority out of range for {item_id}")
            if replication < limits["replication_bounds"][0] or replication > limits["replication_bounds"][1]:
                errors.append(f"replication out of range for {item_id}")

            enabled.append(entry)
            region_counts[item["region"]] += 1
            family_counts[item["queue_family"]] += 1
            risk_counts[item["risk_class"]] += 1
            ring_counts[item["ownership_ring"]] += 1
            priority_counts[priority] += 1
            allocation_cost += allocation * item["allocation_cost"]
            replication_cost += replication * item["replication_cost"]
            control_cost += priority * item["control_cost"]
        else:
            if abs(float(allocation)) > 1e-9:
                errors.append(f"disabled item must use allocation_fraction 0 for {item_id}")
            if priority != 0:
                errors.append(f"disabled item must use priority_tier 0 for {item_id}")
            if replication != 0:
                errors.append(f"disabled item must use replication_factor 0 for {item_id}")

    if len(seen) != len(items):
        errors.append("every queue shard must appear exactly once")

    enabled_count = len(enabled)
    if enabled_count < limits["enabled_bounds"]["min"] or enabled_count > limits["enabled_bounds"]["max"]:
        errors.append("enabled shard count outside allowed range")
    if allocation_cost - 1e-9 > limits["budgets"]["allocation_budget"]:
        errors.append("allocation budget exceeded")
    if replication_cost - 1e-9 > limits["budgets"]["replication_budget"]:
        errors.append("replication budget exceeded")
    if control_cost - 1e-9 > limits["budgets"]["control_budget"]:
        errors.append("control budget exceeded")

    for region, minimum in limits["region_minimums"].items():
        if region_counts[region] < minimum:
            errors.append(f"region minimum not met for {region}")
    for family, minimum in limits["family_minimums"].items():
        if family_counts[family] < minimum:
            errors.append(f"queue family minimum not met for {family}")
    for risk, minimum in limits["risk_minimums"].items():
        if risk_counts[risk] < minimum:
            errors.append(f"risk minimum not met for {risk}")
    for ring, maximum in limits["ring_caps"].items():
        if ring_counts[ring] > maximum:
            errors.append(f"ownership ring cap exceeded for {ring}")
    for priority, minimum in limits["priority_minimums"].items():
        if priority_counts[int(priority)] < minimum:
            errors.append(f"priority minimum not met for {priority}")

    hi_coverage = sum(1 for entry in enabled if entry["priority_tier"] >= 4 and entry["replication_factor"] >= 2)
    if hi_coverage < limits["high_priority_replication_minimum"]:
        errors.append("not enough high-priority replicated drains")

    usage = {
        "enabled_count": enabled_count,
        "allocation_budget_used": round(allocation_cost, 3),
        "replication_budget_used": round(replication_cost, 3),
        "control_budget_used": round(control_cost, 3),
        "region_counts": dict(region_counts),
        "family_counts": dict(family_counts),
    }
    return errors, usage


def _plateau_gain(item, allocation, scenario):
    center = item["plateau_center"] + scenario["mode_plateau_shift"][scenario["incident_mode"]]
    width = item["plateau_width"]
    if abs(allocation - center) <= width:
        return 1.0 + item["handoff_affinity"] * scenario["handoff_weight"]
    return 1.0


def _replication_fit(item, replication, scenario):
    desired = item["preferred_replication"]
    if scenario["incident_mode"] == "bridge-split":
        desired = min(4, desired + 1)
    elif scenario["incident_mode"] == "remote-spill":
        desired = max(1, desired - 1)
    gap = abs(replication - desired)
    return max(0.62, 1.0 - 0.11 * gap)


def _priority_fit(item, priority, scenario):
    target = item["priority_bias"]
    if item["risk_class"] == "strict":
        target = min(5, target + 1)
    if scenario["tail_pressure"] > 1.0 and item["workload_profile"] in {"interactive", "fanout"}:
        target = min(5, target + 1)
    gap = abs(priority - target)
    return max(0.58, 1.0 - 0.085 * gap)


def _scenario_resilience(item, entry, scenario):
    allocation = float(entry["allocation_fraction"])
    priority = entry["priority_tier"]
    replication = entry["replication_factor"]
    region_mult = scenario["region_pressure"][item["region"]]
    family_mult = scenario["family_pressure"][item["queue_family"]]
    risk_mult = scenario["risk_pressure"][item["risk_class"]]
    workload_mult = scenario["workload_pressure"][item["workload_profile"]]
    alloc_shape = math.exp(-((allocation - item["sweet_spot"]) ** 2) / item["allocation_variance"])
    plateau = _plateau_gain(item, allocation, scenario)
    saturation = 1.0 - max(0.0, allocation - item["saturation_trigger"]) * item["saturation_sensitivity"] * scenario["burst_penalty"][item["workload_profile"]]
    priority_fit = _priority_fit(item, priority, scenario)
    repl_fit = _replication_fit(item, replication, scenario)
    locality = 1.0 + item["locality_gain"] * scenario["locality_weight"]
    hidden = 1.0
    if (
        item["region_role"] == "bridge"
        and priority >= 4
        and 0.41 <= allocation <= 0.63
        and replication >= 2
    ):
        hidden += item["handoff_affinity"] * scenario["bridge_bonus_weight"]
    raw = (
        item["base_resilience_gain"]
        * region_mult
        * family_mult
        * risk_mult
        * workload_mult
        * alloc_shape
        * plateau
        * max(0.48, saturation)
        * priority_fit
        * repl_fit
        * locality
        * hidden
    )
    return min(0.98, raw)


def _scenario_latency(item, entry, scenario):
    allocation = float(entry["allocation_fraction"])
    priority = entry["priority_tier"]
    replication = entry["replication_factor"]
    queue_penalty = 0.18 + max(0.0, allocation - item["latency_trigger"]) * item["fragility"]
    spread_bonus = 1.0 + min(0.2, replication * 0.03 + priority * 0.014)
    tail_fit = 1.0 + item["tail_resilience"] * scenario["tail_pressure"]
    hidden = 1.0
    if scenario["incident_mode"] == "region-evac" and item["region_role"] == "bridge" and replication >= 3:
        hidden += 0.08
    raw = item["base_latency_relief"] * spread_bonus * tail_fit * hidden - queue_penalty
    return max(0.0, min(0.96, raw))


def _scenario_efficiency(item, entry, scenario):
    allocation = float(entry["allocation_fraction"])
    priority = entry["priority_tier"]
    replication = entry["replication_factor"]
    fixed = allocation * item["allocation_cost"] * 0.0125
    replicated = replication * item["replication_cost"] * 0.015
    control = priority * item["control_cost"] * 0.0105
    waste = max(0.0, allocation - item["sweet_spot"]) * item["waste_sensitivity"]
    penalty = (fixed + replicated + control + waste) * scenario["cost_pressure"]
    return max(0.0, min(1.0, 1.0 - penalty))


def score_resilience(plan_entries, items, scenarios):
    item_idx = {item["item_id"]: item for item in items}
    enabled = [entry for entry in plan_entries if entry["enabled"]]
    total = 0.0
    for scenario in scenarios:
        family_region_cover = defaultdict(float)
        region_cover = Counter()
        for entry in enabled:
            item = item_idx[entry["item_id"]]
            key = (item["queue_family"], item["region"])
            contrib = _scenario_resilience(item, entry, scenario)
            family_region_cover[key] = 1.0 - (1.0 - family_region_cover[key]) * (1.0 - contrib)
            region_cover[item["region"]] += contrib
        primary = sum(family_region_cover.values()) / len(family_region_cover) if family_region_cover else 0.0
        spread = sum(
            min(1.0, region_cover[region] / scenario["region_targets"][region])
            for region in scenario["region_targets"]
        ) / len(scenario["region_targets"])
        total += max(0.0, min(1.0, 0.68 * primary + 0.32 * spread))
    return round(max(0.0, min(1.0, total / len(scenarios))), 4)


def score_latency(plan_entries, items, scenarios, limits):
    item_idx = {item["item_id"]: item for item in items}
    enabled = [entry for entry in plan_entries if entry["enabled"]]
    total = 0.0
    for scenario in scenarios:
        family_gain = defaultdict(float)
        priority_counts = Counter()
        for entry in enabled:
            item = item_idx[entry["item_id"]]
            gain = _scenario_latency(item, entry, scenario)
            family_gain[item["queue_family"]] += gain * scenario["family_pressure"][item["queue_family"]]
            priority_counts[entry["priority_tier"]] += 1
        gain_score = sum(
            min(1.0, family_gain[family] / scenario["family_targets"][family])
            for family in scenario["family_targets"]
        ) / len(scenario["family_targets"])
        balance_penalty = sum(
            abs(priority_counts[level] - limits["priority_targets"][str(level)])
            for level in range(1, 6)
        ) / (len(enabled) + 12.0 if enabled else 12.0)
        total += max(0.0, min(1.0, gain_score * (1.0 - 0.29 * balance_penalty)))
    return round(max(0.0, min(1.0, total / len(scenarios))), 4)


def score_efficiency(plan_entries, items, scenarios, limits):
    item_idx = {item["item_id"]: item for item in items}
    enabled = [entry for entry in plan_entries if entry["enabled"]]
    alloc_used = sum(float(entry["allocation_fraction"]) * item_idx[entry["item_id"]]["allocation_cost"] for entry in enabled)
    repl_used = sum(entry["replication_factor"] * item_idx[entry["item_id"]]["replication_cost"] for entry in enabled)
    ctrl_used = sum(entry["priority_tier"] * item_idx[entry["item_id"]]["control_cost"] for entry in enabled)
    budget_shape = (
        0.39 * (1.0 - alloc_used / limits["budgets"]["allocation_budget"])
        + 0.31 * (1.0 - repl_used / limits["budgets"]["replication_budget"])
        + 0.30 * (1.0 - ctrl_used / limits["budgets"]["control_budget"])
    )
    total = 0.0
    for scenario in scenarios:
        running = 0.0
        for entry in enabled:
            item = item_idx[entry["item_id"]]
            running += _scenario_efficiency(item, entry, scenario)
        scenario_eff = running / max(len(enabled), 1)
        total += max(0.0, min(1.0, 0.78 * scenario_eff + 0.22 * max(0.0, budget_shape)))
    return round(max(0.0, min(1.0, total / len(scenarios))), 4)


def evaluate(input_dir: str | Path = INPUT_DIR, output_dir: str | Path = OUTPUT_DIR):
    items, scenarios, limits = load_inputs(input_dir)
    plan, error = load_plan(output_dir)
    if error:
        return error

    structural = validate_plan_structure(plan)
    if structural:
        return {"total_score": 0.0, "penalty": structural[0], "violations": structural[:10]}

    violations, usage = validate_constraints(items, limits, plan["items"])
    if violations:
        return {"total_score": 0.0, "penalty": violations[0], "violations": violations[:10]}

    resilience_score = score_resilience(plan["items"], items, scenarios)
    latency_score = score_latency(plan["items"], items, scenarios, limits)
    efficiency_score = score_efficiency(plan["items"], items, scenarios, limits)
    total = round(
        max(
            0.0,
            min(
                1.0,
                resilience_score * limits["weights"]["resilience_score"]
                + latency_score * limits["weights"]["latency_score"]
                + efficiency_score * limits["weights"]["efficiency_score"],
            ),
        ),
        4,
    )
    return {
        "total_score": total,
        "resilience_score": resilience_score,
        "latency_score": latency_score,
        "efficiency_score": efficiency_score,
        "enabled_count": usage["enabled_count"],
        "allocation_budget_used": usage["allocation_budget_used"],
        "replication_budget_used": usage["replication_budget_used"],
        "control_budget_used": usage["control_budget_used"],
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))

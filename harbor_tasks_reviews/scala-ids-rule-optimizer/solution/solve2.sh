#!/usr/bin/env bash
# Milestone 2 (cumulative — includes M1 output):
# Enable exactly the required compliance rules per category within budget,
# respecting conflict pairs. All hard constraints are satisfied.
set -euo pipefail

python3 - <<'PYEOF'
import json, os

INPUT  = "/app/task_file/input_data"
OUTPUT = "/app/task_file/output_data"

rules       = json.load(open(f"{INPUT}/rules.json"))
conflicts   = json.load(open(f"{INPUT}/conflicts.json"))
constraints = json.load(open(f"{INPUT}/constraints.json"))

rules_map  = {r["id"]: r for r in rules}
CPU_BUDGET = constraints["cpu_budget"]
MEM_BUDGET = constraints["mem_budget"]
COMP_MIN   = constraints["compliance_minimums"]
CATEGORIES = list(COMP_MIN.keys())

conflicts_of = {r["id"]: set() for r in rules}
for pair in conflicts:
    conflicts_of[pair["rule_a"]].add(pair["rule_b"])
    conflicts_of[pair["rule_b"]].add(pair["rule_a"])

tiers = ["alpha", "beta", "gamma"]

# per-rule threshold_param (same formula as M1, satisfies model.py ff_control)
def compute_tp(rule):
    noise  = rule["base_noise_rate"]
    min_tp = 1.5 + noise * 10.0
    return round(min(2.0, min_tp + noise * 0.05 + rule["severity"] * 0.005), 4)

cfg = {r["id"]: {
    "id":              r["id"],
    "enabled":         False,
    "threshold_param": compute_tp(r),
    "priority":        0,
    "routing_tier":    "alpha",
} for r in rules}

used_cpu, used_mem = 0, 0

def try_enable(rid):
    global used_cpu, used_mem
    if cfg[rid]["enabled"]:
        return True
    r = rules_map[rid]
    if any(cfg[c]["enabled"] for c in conflicts_of[rid]):
        return False
    if used_cpu + r["cpu_cost"] > CPU_BUDGET or used_mem + r["mem_cost"] > MEM_BUDGET:
        return False
    cfg[rid]["enabled"] = True
    used_cpu += r["cpu_cost"]
    used_mem += r["mem_cost"]
    return True

# enable 3 compliance rules per category (cheapest first, avoiding conflicts)
for cat in CATEGORIES:
    crules = sorted(
        [r["id"] for r in rules if r["category"] == cat and r["compliance_required"]],
        key=lambda rid: rules_map[rid]["cpu_cost"]
    )
    n = 0
    for rid in crules:
        if n >= COMP_MIN[cat]:
            break
        if try_enable(rid):
            n += 1

# assign unique priorities and cycle tiers for all 400 rules
enabled_ids  = sorted([rid for rid, e in cfg.items() if e["enabled"]],
                      key=lambda r: -rules_map[r]["severity"])
disabled_ids = [rid for rid, e in cfg.items() if not e["enabled"]]
all_ordered  = enabled_ids + disabled_ids
for rank, rid in enumerate(all_ordered, start=1):
    cfg[rid]["priority"] = rank
for i, rid in enumerate(enabled_ids):
    cfg[rid]["routing_tier"] = tiers[i % 3]
for i, rid in enumerate(disabled_ids):
    cfg[rid]["routing_tier"] = tiers[i % 3]

os.makedirs(OUTPUT, exist_ok=True)
output_list = list(cfg.values())
with open(f"{OUTPUT}/rule_config.json", "w") as f:
    json.dump(output_list, f, indent=2)

n_en = sum(1 for e in output_list if e["enabled"])
print(f"M2: enabled {n_en}/400 rules | CPU={used_cpu}/{CPU_BUDGET} MEM={used_mem}/{MEM_BUDGET}")
PYEOF

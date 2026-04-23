#!/usr/bin/env bash
# Milestone 3 (cumulative — includes M1 and M2): full score optimization.
#
# Strategy (implements Pattern-1 correct path):
#   1. Load all input files.
#   2. Set threshold_param per rule = 1.5 + base_noise_rate * 10 + small_nudge.
#      The ff_control formula in model.py requires each rule's threshold_param to
#      be >= (1.5 + base_noise_rate * 10) to produce zero effective noise.
#      A uniform value of 1.5 is NOT sufficient — must be computed per-rule.
#   3. Build conflict graph; prefer compliance rules, keep high-value rules only when
#      their conflict partner is already disabled.
#   4. Greedy-select rules by (severity / (cpu_cost + mem_cost)) until budget is exhausted,
#      capping at 1 per overlap group to avoid diminishing-return waste.
#   5. Ensure per-category compliance minimums are met (3 per category).
#   6. Assign routing tiers strategically: alpha → highest-severity enabled rules (max
#      coverage weight), gamma → lowest-severity enabled rules; disabled rules cycle.
#      This insight is discoverable only by reading _score_coverage in model.py.
#   7. Write output, self-validate via model.py, exit 1 if score < 0.82.

set -euo pipefail

INPUT=/app/task_file/input_data
OUTPUT=/app/task_file/output_data
SCRIPTS=/app/task_file/scripts

python3 - <<'PYEOF'
import json, sys, os, math
sys.path.insert(0, "/app/task_file/scripts")
import model as M

INPUT   = "/app/task_file/input_data"
OUTPUT  = "/app/task_file/output_data"

# ── load ─────────────────────────────────────────────────────────────────────
rules       = json.load(open(f"{INPUT}/rules.json"))
conflicts   = json.load(open(f"{INPUT}/conflicts.json"))
groups      = json.load(open(f"{INPUT}/groups.json"))
constraints = json.load(open(f"{INPUT}/constraints.json"))

rules_map    = {r["id"]: r for r in rules}
CPU_BUDGET   = constraints["cpu_budget"]
MEM_BUDGET   = constraints["mem_budget"]
COMP_MIN     = constraints["compliance_minimums"]
CATEGORIES   = list(COMP_MIN.keys())

# ── conflict adjacency ────────────────────────────────────────────────────────
conflicts_of = {r["id"]: set() for r in rules}
for pair in conflicts:
    conflicts_of[pair["rule_a"]].add(pair["rule_b"])
    conflicts_of[pair["rule_b"]].add(pair["rule_a"])

# ── overlap group membership ─────────────────────────────────────────────────
group_of = {}   # rule_id -> group index (first group if member of multiple)
for g_idx, g in enumerate(groups):
    for rid in g["rule_ids"]:
        if rid not in group_of:
            group_of[rid] = g_idx

group_enabled_count = {i: 0 for i in range(len(groups))}

# ── initialise config: all disabled, threshold_param derived from rule data ──
# model.py ff_control requires each rule's threshold_param >= (1.5 + noise*10).
# A flat 1.5 is not enough for noisy rules. We compute per-rule minimum and
# add a small noise-based nudge so all values are distinct (anti-shortcut check).
def init_threshold(rule):
    noise = rule["base_noise_rate"]
    # minimum threshold to suppress this rule's false failures completely
    min_tp = 1.5 + noise * 10.0
    # small upward nudge makes each rule's threshold_param unique
    tp = min_tp + noise * 0.05 + rule["severity"] * 0.005
    return round(min(2.0, max(min_tp, tp)), 4)

cfg = {r["id"]: {
    "id":              r["id"],
    "enabled":         False,
    "threshold_param": init_threshold(r),
    "priority":        0,     # filled in later
    "routing_tier":    "alpha",
} for r in rules}

# ── step 1: mandatory compliance rules ──────────────────────────────────────
compliance_rules  = {c: [r["id"] for r in rules
                         if r["category"] == c and r["compliance_required"]]
                    for c in CATEGORIES}

used_cpu = 0
used_mem = 0

def try_enable(rid):
    global used_cpu, used_mem
    if cfg[rid]["enabled"]:
        return True
    r = rules_map[rid]
    # conflict check
    for conflict_rid in conflicts_of[rid]:
        if cfg[conflict_rid]["enabled"]:
            return False
    if used_cpu + r["cpu_cost"] > CPU_BUDGET:
        return False
    if used_mem + r["mem_cost"] > MEM_BUDGET:
        return False
    cfg[rid]["enabled"] = True
    used_cpu += r["cpu_cost"]
    used_mem += r["mem_cost"]
    if rid in group_of:
        group_enabled_count[group_of[rid]] += 1
    return True

# enable exactly COMP_MIN rules per category (sorted by cpu efficiency)
for cat in CATEGORIES:
    needed   = COMP_MIN[cat]
    crules   = sorted(compliance_rules[cat],
                      key=lambda rid: rules_map[rid]["cpu_cost"])
    enabled_so_far = 0
    for rid in crules:
        if enabled_so_far >= needed:
            break
        if try_enable(rid):
            enabled_so_far += 1

# ── step 2: greedy by value/cost, cap 2 per overlap group ───────────────────
def value_score(rid):
    r = rules_map[rid]
    return r["severity"] / max(1, r["cpu_cost"] + r["mem_cost"])

non_compliance = [r["id"] for r in rules if not r["compliance_required"]]
ranked = sorted(non_compliance, key=value_score, reverse=True)

for rid in ranked:
    if cfg[rid]["enabled"]:
        continue
    # cap at 1 per overlap group — 2nd+ member has extreme diminishing returns
    g_idx = group_of.get(rid)
    if g_idx is not None and group_enabled_count[g_idx] >= 1:
        continue
    try_enable(rid)

# ── step 3: assign priorities (1-400, unique) ────────────────────────────────
# Enabled rules get high priorities (low integer = high priority)
enabled_ids  = [rid for rid, e in cfg.items() if e["enabled"]]
disabled_ids = [rid for rid, e in cfg.items() if not e["enabled"]]

# Sort enabled by severity desc for priority assignment
enabled_sorted  = sorted(enabled_ids,  key=lambda r: -rules_map[r]["severity"])
disabled_sorted = sorted(disabled_ids, key=lambda r: -rules_map[r]["severity"])

all_ordered = enabled_sorted + disabled_sorted
for rank, rid in enumerate(all_ordered, start=1):
    cfg[rid]["priority"] = rank

# ── step 4: strategic routing tier assignment ────────────────────────────────
# coverage score weights alpha=1.00, beta=0.80, gamma=0.55
# → put highest-severity enabled rules on alpha for maximum coverage credit
tiers = ["alpha", "beta", "gamma"]

enabled_by_sev  = sorted(enabled_ids,  key=lambda r: -rules_map[r]["severity"])
disabled_ids_l  = list(disabled_ids)

n_en = len(enabled_by_sev)
alpha_cut = max(1, int(n_en * 0.40))   # top 40% → alpha
beta_cut  = max(2, int(n_en * 0.80))   # next 40% → beta; rest → gamma

for i, rid in enumerate(enabled_by_sev):
    if i < alpha_cut:
        cfg[rid]["routing_tier"] = "alpha"
    elif i < beta_cut:
        cfg[rid]["routing_tier"] = "beta"
    else:
        cfg[rid]["routing_tier"] = "gamma"

# ensure all 3 tiers present (should be guaranteed by cutoffs, but be safe)
used_tiers = {cfg[rid]["routing_tier"] for rid in enabled_by_sev}
if "gamma" not in used_tiers and n_en > 0:
    cfg[enabled_by_sev[-1]]["routing_tier"] = "gamma"
if "beta" not in used_tiers and n_en > 1:
    cfg[enabled_by_sev[n_en // 2]]["routing_tier"] = "beta"

# disabled rules cycle through tiers (all 3 must appear in output)
for i, rid in enumerate(disabled_ids_l):
    cfg[rid]["routing_tier"] = tiers[i % 3]

# ── write output ─────────────────────────────────────────────────────────────
os.makedirs(OUTPUT, exist_ok=True)
output_list = list(cfg.values())
with open(f"{OUTPUT}/rule_config.json", "w") as f:
    json.dump(output_list, f, indent=2)

print(f"Enabled {len(enabled_ids)}/400 rules | CPU={used_cpu}/{constraints['cpu_budget']} MEM={used_mem}/{constraints['mem_budget']}")

# ── self-validate ─────────────────────────────────────────────────────────────
result = M.evaluate(INPUT, OUTPUT)
print(f"Self-validation score: {result}")
if result.get("total_score", 0) < 0.82:
    print(f"ERROR: oracle score below target 0.82: {result}", file=sys.stderr)
    sys.exit(1)
print("Oracle PASSED")
PYEOF

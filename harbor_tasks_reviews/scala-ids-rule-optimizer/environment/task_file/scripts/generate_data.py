"""
Deterministic data generator for scala-ids-rule-optimizer.
Run once at Docker build time to populate input_data/.
Implements the exact Pattern-1 (Binary Selection with Conflict Pairs) data spec.
"""

import json
import os
import random

SEED = 20240901
rng  = random.Random(SEED)

OUT  = os.path.join(os.path.dirname(__file__), "..", "input_data")
os.makedirs(OUT, exist_ok=True)

# ── constants (Pattern 1 spec) ──────────────────────────────────────────────
CATEGORIES = ["network", "auth", "file", "process", "registry",
              "api", "dns", "email", "web", "crypto"]
N_RULES          = 400       # 40 per category
N_RECORDS        = 3000      # 30 % risky, 70 % safe
N_CONFLICTS      = 80        # 40 cross-type high-value ↔ compliance-required, 40 intra
N_OVERLAP_GROUPS = 12
CPU_BUDGET       = 280       # total cpu across enabled rules ≤ 280 (tight)
MEM_BUDGET       = 395       # total mem across enabled rules ≤ 395 (tight)
ROUTING_TIERS    = ["alpha", "beta", "gamma"]

# diminishing-returns multipliers for overlap groups (aggressive decay)
TIER_MULT = [1.00, 0.50, 0.20, 0.05]   # 1st … 4th+ rule in same group

# ── 1. rules ────────────────────────────────────────────────────────────────
# Within each category, rules are assigned a severity rank; the top-8 per
# category are high-value detectors; 5 per category are compliance-required.
rules = []
rule_ids_by_cat = {c: [] for c in CATEGORIES}

for cat_idx, cat in enumerate(CATEGORIES):
    for local_idx in range(40):
        rule_id = f"{cat}_{local_idx:02d}"
        is_high_value  = local_idx < 8          # top-8 in category
        is_compliance  = 30 <= local_idx < 35   # slots 30-34

        # severity drives detection weight
        if is_high_value:
            severity = rng.uniform(0.70, 0.95)
        elif is_compliance:
            severity = rng.uniform(0.20, 0.40)
        else:
            severity = rng.uniform(0.30, 0.65)

        cpu = rng.randint(3, 9) if is_high_value else rng.randint(1, 5)
        mem = rng.randint(4, 12) if is_high_value else rng.randint(2, 8)

        base_noise  = round(rng.uniform(0.005, 0.025), 4)
        det_thresh  = round(rng.uniform(0.28, 0.55), 3)

        rules.append({
            "id":                 rule_id,
            "category":           cat,
            "name":               f"Detect-{cat.upper()}-{local_idx:02d}",
            "severity":           round(severity, 4),
            "cpu_cost":           cpu,
            "mem_cost":           mem,
            "base_noise_rate":    base_noise,
            "detection_threshold": det_thresh,
            "compliance_required": is_compliance,
        })
        rule_ids_by_cat[cat].append(rule_id)

with open(os.path.join(OUT, "rules.json"), "w") as f:
    json.dump(rules, f, indent=2)

# ── 2. simulation records ────────────────────────────────────────────────────
records = []
n_risky = int(N_RECORDS * 0.30)
n_safe  = N_RECORDS - n_risky

for i in range(n_safe):
    records.append({
        "id":       f"safe_{i:05d}",
        "features": [round(rng.uniform(0.00, 0.22), 4) for _ in range(6)],
        "is_risky": False,
    })
for i in range(n_risky):
    records.append({
        "id":       f"risky_{i:05d}",
        "features": [round(rng.uniform(0.70, 1.00), 4) for _ in range(6)],
        "is_risky": True,
    })

rng.shuffle(records)
with open(os.path.join(OUT, "records.json"), "w") as f:
    json.dump(records, f, indent=2)

# ── 3. conflict pairs ────────────────────────────────────────────────────────
# 30 pairs link a high-value rule with a compliance-required rule across
# categories.  The remaining 30 pairs are intra-category.
all_high   = [r["id"] for r in rules if r["id"].endswith(tuple(f"_{i:02d}" for i in range(8)))]
all_comply = [r["id"] for r in rules if r["compliance_required"]]

conflicts = []
used = set()

# 40 cross-type pairs (high-value ↔ compliance-required)
hv_pool  = rng.sample(all_high,   min(80, len(all_high)))
cp_pool  = rng.sample(all_comply, min(80, len(all_comply)))
for a, b in zip(hv_pool[:40], cp_pool[:40]):
    key = tuple(sorted([a, b]))
    if key not in used:
        conflicts.append({"rule_a": a, "rule_b": b})
        used.add(key)

# 30 intra-category pairs
attempts = 0
while len(conflicts) < N_CONFLICTS and attempts < 10000:
    attempts += 1
    cat = rng.choice(CATEGORIES)
    pool = rule_ids_by_cat[cat]
    a, b = rng.sample(pool, 2)
    key  = tuple(sorted([a, b]))
    if key not in used:
        conflicts.append({"rule_a": a, "rule_b": b})
        used.add(key)

with open(os.path.join(OUT, "conflicts.json"), "w") as f:
    json.dump(conflicts, f, indent=2)

# ── 4. overlap groups ────────────────────────────────────────────────────────
# 12 groups of 3-5 rules each; rules in the same group share detection surface,
# so each additional enabled rule yields diminishing marginal benefit.
all_ids    = [r["id"] for r in rules]
groups_out = []
used_in_grp = set()

for g in range(N_OVERLAP_GROUPS):
    # prefer high-severity rules for groups to create interesting tradeoffs
    candidates = [r["id"] for r in rules
                  if r["id"] not in used_in_grp and r["severity"] > 0.50]
    size   = rng.randint(3, 5)
    chosen = rng.sample(candidates, min(size, len(candidates)))
    for rid in chosen:
        used_in_grp.add(rid)
    groups_out.append({
        "group_id":      f"group_{g:02d}",
        "rule_ids":      chosen,
        "tier_multipliers": TIER_MULT,
    })

with open(os.path.join(OUT, "groups.json"), "w") as f:
    json.dump(groups_out, f, indent=2)

# ── 5. constraints ───────────────────────────────────────────────────────────
# Per-category: at least 2 compliance rules must be enabled.
compliance_minimums = {cat: 3 for cat in CATEGORIES}

constraints = {
    "cpu_budget":            CPU_BUDGET,
    "mem_budget":            MEM_BUDGET,
    "routing_tiers":         ROUTING_TIERS,
    "priority_range":        [1, 400],
    "threshold_param_range": [0.5, 2.0],
    "compliance_minimums":   compliance_minimums,
    "note_priority":         "all 400 priority values must be unique integers in [1, 400]",
}

with open(os.path.join(OUT, "constraints.json"), "w") as f:
    json.dump(constraints, f, indent=2)

print("Input data generated successfully.")
print(f"  rules:     {len(rules)}")
print(f"  records:   {len(records)}")
print(f"  conflicts: {len(conflicts)}")
print(f"  groups:    {len(groups_out)}")

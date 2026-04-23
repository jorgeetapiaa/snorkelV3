#!/usr/bin/env bash
# Milestone 1: produce a valid rule_config.json with correct schema.
# All rules are disabled — no budget/conflict/compliance logic needed yet.
# threshold_param is computed per-rule from base_noise_rate (required by model.py).
set -euo pipefail

python3 - <<'PYEOF'
import json, os

INPUT  = "/app/task_file/input_data"
OUTPUT = "/app/task_file/output_data"

rules = json.load(open(f"{INPUT}/rules.json"))
tiers = ["alpha", "beta", "gamma"]

cfg = []
for i, r in enumerate(rules, start=1):
    noise  = r["base_noise_rate"]
    # per-rule minimum to satisfy model.py ff_control formula
    min_tp = 1.5 + noise * 10.0
    tp     = round(min(2.0, min_tp + noise * 0.05 + r["severity"] * 0.005), 4)
    cfg.append({
        "id":              r["id"],
        "enabled":         False,
        "threshold_param": tp,
        "priority":        i,
        "routing_tier":    tiers[(i - 1) % 3],
    })

os.makedirs(OUTPUT, exist_ok=True)
with open(f"{OUTPUT}/rule_config.json", "w") as f:
    json.dump(cfg, f, indent=2)

n_unique = len({e["threshold_param"] for e in cfg})
print(f"M1: wrote {len(cfg)} entries | unique threshold_params: {n_unique}")
PYEOF

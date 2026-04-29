#!/usr/bin/env bash
# Milestone 1 oracle: derive ghost_report.json from /app/data/logs/simulation.csv.
set -euo pipefail

python3 - <<'PY'
import csv
import json
from collections import defaultdict
from pathlib import Path

DEFAULTS = {
    "tank":    {"position_x": 0.0, "position_y": 0.0, "velocity_x": 0.0,
                "velocity_y": 0.0, "health": 300.0, "ammo": 20.0, "armor": 100.0},
    "drone":   {"position_x": 0.0, "position_y": 0.0, "velocity_x": 0.0,
                "velocity_y": 0.0, "health": 100.0, "battery": 100.0},
    "cruiser": {"position_x": 0.0, "position_y": 0.0, "velocity_x": 0.0,
                "velocity_y": 0.0, "health": 800.0, "fuel": 100.0, "crew": 10.0},
}

data = defaultdict(lambda: defaultdict(dict))
etypes = {}
with open("/app/data/logs/simulation.csv") as f:
    for row in csv.DictReader(f):
        eid = int(row["entity_id"])
        frame = int(row["frame"])
        comp = row["component_name"]
        val = float(row["component_value"])
        data[eid][frame][comp] = val
        etypes[eid] = row["entity_type"]

spawn = {eid: min(frames.keys()) for eid, frames in data.items()}
last  = {eid: max(frames.keys()) for eid, frames in data.items()}

ghosts = []
for eid in sorted(data.keys()):
    et = etypes[eid]
    sf = spawn[eid]
    spawn_vals = data[eid][sf]
    defaults = DEFAULTS[et]
    anomalies = {c: v for c, v in spawn_vals.items()
                 if abs(v - defaults[c]) > 0.001}
    if not anomalies:
        continue
    candidates = []
    for cand_eid, cand_last in last.items():
        if cand_eid == eid or etypes[cand_eid] != et or cand_last >= sf:
            continue
        cand_final = data[cand_eid][cand_last]
        match = sum(1 for c, v in anomalies.items()
                    if c in cand_final and abs(cand_final[c] - v) < 0.001)
        if match > 0:
            candidates.append((match, cand_last, cand_eid))
    if not candidates:
        continue
    candidates.sort(key=lambda x: (-x[0], -x[1]))
    src = candidates[0][2]
    src_last = data[src][last[src]]
    for c, v in anomalies.items():
        if c not in src_last or abs(src_last[c] - v) > 0.001:
            continue
        ghosts.append({
            "new_entity_id": eid,
            "ghost_source_id": src,
            "frame": sf,
            "component": c,
            "ghost_value": round(v, 4),
        })

Path("/app/ghost_report.json").write_text(json.dumps(ghosts, indent=2))
print(f"wrote /app/ghost_report.json with {len(ghosts)} entries")
PY

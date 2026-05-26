#!/usr/bin/env bash
set -euo pipefail

cp /solution/solve.go /app/water_plant_pump_dosing_planner.go
/usr/local/go/bin/go build -o /tmp/water_plant_pump_dosing_planner /app/water_plant_pump_dosing_planner.go
/tmp/water_plant_pump_dosing_planner /app/task_file/input_data /app/task_file/output_data

python3 - <<'PY'
import json
import sys

sys.path.insert(0, "/app/task_file/scripts")
from model import evaluate  # noqa: E402

score = evaluate(verbose=False)
print(json.dumps(score, sort_keys=True))
if score.get("penalty") or score.get("error"):
    raise SystemExit(1)
if score["total_score"] < 0.84:
    raise SystemExit(1)
PY

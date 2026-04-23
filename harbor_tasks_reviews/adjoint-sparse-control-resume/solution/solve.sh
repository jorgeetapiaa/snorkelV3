#!/usr/bin/env bash
set -euo pipefail

cd /app

cat > crates/tile-cache/src/layer.rs <<'EOF'
use shadow_types::{CompressedStep, ControlTape, HydrationRole};

/// Tape hydration applies compressed bundle samples back onto mask bookkeeping.
pub struct TapeHydration;

pub fn hydrate_tape(mut tape: ControlTape, role: HydrationRole, catalog_present: bool) -> ControlTape {
    if !catalog_present {
        tape.stages = tape
            .stages
            .into_iter()
            .map(|mut step| {
                match role {
                    HydrationRole::Playback => scrub_playback_pairs(&mut step),
                    HydrationRole::Sensitivity => {}
                }
                step
            })
            .collect();
    }
    tape
}

fn scrub_playback_pairs(step: &mut CompressedStep) {
    step.pairs.retain(|(_, value)| value.abs() > f64::EPSILON);
}
EOF

cargo build --release
install -m755 target/release/phase-entry /app/bin/phase-entry

cat > /tmp/oracle_emit_check.py <<'PY'
import json
import math
import sys


def forward_x(profile):
    x = float(profile["initial_x"])
    dt = float(profile["dt"])
    phi = profile["phi"]
    mask = profile["mask"]["ordered_slots"]
    for row in profile["controls_per_stage"]:
        inc = 0.0
        for slot, val in zip(mask, row, strict=True):
            inc += dt * float(phi[slot]) * float(val)
        x += inc
    return x


def expected_gradient(profile):
    final_x = forward_x(profile)
    lam = final_x
    dt = float(profile["dt"])
    phi = profile["phi"]
    dim = int(profile["dimension"])
    grad = [0.0] * dim
    for _ in range(int(profile["stage_count"])):
        for slot in profile["mask"]["ordered_slots"]:
            grad[slot] += lam * dt * float(phi[slot])
    return grad


emit_path = sys.argv[1]
scenario_path = sys.argv[2]

with open(emit_path, "r", encoding="utf-8") as handle:
    payload = json.load(handle)
with open(scenario_path, "r", encoding="utf-8") as handle:
    profile = json.load(handle)

expected = expected_gradient(profile)
for idx, (left, right) in enumerate(zip(payload["gradient"], expected, strict=True)):
    if not math.isclose(left, right, rel_tol=1e-9, abs_tol=1e-9):
        print(f"mismatch at {idx}: {left} vs {right}", file=sys.stderr)
        sys.exit(1)
PY

verify_forward_bundles() {
  /app/bin/phase-entry forward-scan --storage "/app/data/scenario_a/storage"
  /app/bin/phase-entry forward-scan --storage "/app/data/scenario_b/storage"
}

verify_forward_bundles

emit_and_check_numeric() {
  local storage="$1"
  local scenario="$2"
  local tmp_out
  tmp_out="$(mktemp)"
  /app/bin/phase-entry emit-sensitivity \
    --storage "${storage}" \
    --scenario "${scenario}" \
    --output "${tmp_out}"
  python3 /tmp/oracle_emit_check.py "${tmp_out}" "${scenario}"
  rm -f "${tmp_out}"
}

emit_and_check_numeric "/app/data/scenario_a/storage" "/app/data/scenario_a/profile.json"
emit_and_check_numeric "/app/data/scenario_b/storage" "/app/data/scenario_b/profile.json"

mkdir -p /app/output
/app/bin/phase-entry emit-sensitivity \
  --storage "/app/data/scenario_a/storage" \
  --scenario "/app/data/scenario_a/profile.json" \
  --output "/app/output/sensitivity.json"

rm -f /tmp/oracle_emit_check.py

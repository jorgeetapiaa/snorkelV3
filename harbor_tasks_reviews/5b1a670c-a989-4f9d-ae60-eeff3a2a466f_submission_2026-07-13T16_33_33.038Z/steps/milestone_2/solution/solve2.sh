#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p /workspace/output
cp "$SCRIPT_DIR/fixtures/run-decisions.json" /workspace/output/run-decisions.json
cp "$SCRIPT_DIR/main.go" /workspace/cmd/ballistic-lab/main.go

make -C /workspace bin/ballistic-lab

/workspace/bin/ballistic-lab analyze-profiles \
  --decisions /workspace/output/run-decisions.json \
  --shift-log /workspace/data/operator-shift-log.jsonl \
  --out /workspace/output/profile-analysis.json

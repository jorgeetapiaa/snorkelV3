#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p /workspace/output
cp "$SCRIPT_DIR/fixtures/run-decisions.json" /workspace/output/run-decisions.json
cp "$SCRIPT_DIR/fixtures/profile-analysis.json" /workspace/output/profile-analysis.json
cp "$SCRIPT_DIR/main.go" /workspace/cmd/ballistic-lab/main.go

make -C /workspace bin/ballistic-lab

/workspace/bin/ballistic-lab validate-trends \
  --decisions /workspace/output/run-decisions.json \
  --analysis /workspace/output/profile-analysis.json \
  --out /workspace/output/physics-conclusion.json

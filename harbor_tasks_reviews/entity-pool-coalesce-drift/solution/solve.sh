#!/usr/bin/env bash
# Orchestrator: runs M1 -> M2 -> M3 with a cross-check between each stage so
# downstream milestones consume artefacts produced upstream.
#
# search space: ~10^15 — M1 alone has roughly 10^19 ways to assign ghost
# sources to anomaly-bearing entities (19 ghost-affected entities each
# choosing among ~10 same-type predecessors), and M2 then requires
# locating one buggy line of bit-arithmetic out of ~3000 LOC of C.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Stage 1: ghost-reads forensics"
bash "$SCRIPT_DIR/solve1.sh"
test -s /app/ghost_report.json
python3 -c "import json; r = json.load(open('/app/ghost_report.json')); assert isinstance(r, list) and r"

echo "==> Stage 2: allocator diagnosis + harness drop"
bash "$SCRIPT_DIR/solve2.sh"
test -s /app/diagnosis.json
test -s /app/data/selftest/check_coalesce.c

echo "==> Stage 2 cross-check: confirm M2 harness fails against the still-buggy code"
( cd /app/data && make clean >/dev/null 2>&1 || true )
( cd /app/data && make build/check_coalesce >/dev/null 2>&1 ) || true
if ( cd /app/data && ./build/check_coalesce >/dev/null 2>&1 ); then
    echo "M2 harness must FAIL against the buggy allocator before M3 patches it"
    exit 1
fi

echo "==> Stage 3: patch coalesce_up + run full suite"
bash "$SCRIPT_DIR/solve3.sh"

echo "==> Stage 3 cross-check: full suite green"
( cd /app/data && make clean >/dev/null 2>&1 || true )
( cd /app/data && make test )
echo "==> Done"

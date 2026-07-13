#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier && echo 0 > /logs/verifier/reward.txt
trap 'python3 -c "import os; p=\"/logs/verifier/reward.txt\";
fd=os.open(p, os.O_RDONLY); os.fsync(fd); os.close(fd); os.sync()" 2>/dev/null || true
sync /logs/verifier 2>/dev/null || true
sleep 1' EXIT

if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set." >&2
  exit 1
fi

[ -d /workspace ] || { echo "ERROR: /workspace not found." >&2; exit 1; }

cd /workspace

TEST_DIR="${TEST_DIR:-/tests}"
python3 -m pytest --ctrf /logs/verifier/ctrf.json "$TEST_DIR/test_m1.py" -rA
exit_code=$?

if [ "$exit_code" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

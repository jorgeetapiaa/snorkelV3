#!/bin/bash
set -uo pipefail

TEST_DIR="${TEST_DIR:-/tests}"
mkdir -p /logs/verifier

if [ "$PWD" = "/" ]; then
    echo "Error: verifier must run from a configured working directory."
    echo 0 > /logs/verifier/reward.txt
    exit 0
fi

python -m pytest \
    -o cache_dir=/tmp/pytest_cache \
    --ctrf /logs/verifier/ctrf.json \
    "$TEST_DIR/test_outputs.py" \
    -rA && rc=0 || rc=$?

if [ "$rc" -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi

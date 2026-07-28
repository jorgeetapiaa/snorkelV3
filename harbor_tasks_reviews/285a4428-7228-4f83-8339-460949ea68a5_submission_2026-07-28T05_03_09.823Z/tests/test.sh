#!/usr/bin/env bash
# Verifier: rebuild ip6plan from the current source, then check the
# published address audit against the documented rules. pytest always
# runs, so a CTRF report is always written and every test is counted.

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

TEST_DIR="${TEST_DIR:-/tests}"

cd /app
go build -o /usr/local/bin/ip6plan ./cmd/ip6plan > /logs/verifier/build.log 2>&1 || cat /logs/verifier/build.log >&2

pytest --ctrf /logs/verifier/ctrf.json "$TEST_DIR/test_outputs.py" -rA

if [ $? -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi

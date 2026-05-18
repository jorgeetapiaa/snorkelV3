#!/bin/bash

set -u

TEST_DIR="${TEST_DIR:-/tests}"
cd "$TEST_DIR"

mkdir -p /logs/verifier

status=0

# Install test dependencies
pip install --upgrade pip==24.2 || status=$?

if [ $status -eq 0 ]; then
  pip install \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5 \
    pandas==2.2.0 \
    numpy==1.26.4 || status=$?
fi

# Run tests
if [ $status -eq 0 ]; then
  set +e
  pytest --ctrf /logs/verifier/ctrf.json -rA test_outputs.py | tee /logs/verifier/test-stdout.txt
  status=${PIPESTATUS[0]}
  set -e
fi

# Write reward
if [ $status -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

exit $status


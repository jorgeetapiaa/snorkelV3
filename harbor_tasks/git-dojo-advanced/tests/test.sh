#!/bin/bash

# Install pytest, then run the harbor test suite (no uv dependency to avoid network flakiness).

set -euo pipefail

retry_update() {
  set +e
  for delay in 0 5 10; do
    [ "$delay" -gt 0 ] && sleep "$delay"
    if apt-get update; then
      set -e
      return 0
    fi
  done
  set -e
  return 0
}

retry_update
apt-get install -y curl python3-pip python3-venv

python3 -m venv .tbench-testing
source .tbench-testing/bin/activate
python3 -m pip install --upgrade pip==24.0
python3 -m pip install pytest==8.4.1

python3 -m pytest /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi


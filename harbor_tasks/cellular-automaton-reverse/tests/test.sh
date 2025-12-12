#!/bin/bash

# ANTI-CHEATING: Remove simulator binaries to prevent agents from shelling out
rm -f /usr/local/bin/casim /usr/local/bin/ca_sim 2>/dev/null || true

# ANTI-CHEATING: Generate UNSEEN test cases at runtime with random seeds
# This prevents agents from pre-computing answers for known test cases
# (case_0 is pre-generated for agents; case_1-4 are generated fresh here)
python3 /app/generate_unseen_tests.py

apt-get update
apt-get install -y curl

curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source $HOME/.local/bin/env

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set."
    exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1

uv run pytest /tests/test_outputs.py -rA
EXIT_CODE=$?

mkdir -p /logs/verifier
if [ $EXIT_CODE -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

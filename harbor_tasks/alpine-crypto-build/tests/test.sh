#!/bin/bash
apt-get update
apt-get install -y curl

curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source "$HOME/.local/bin/env"

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set."
    exit 1
fi

uv pip install --system pytest==8.4.1

python3 -m pytest /tests/test_outputs.py -rA
EXIT_CODE=$?

mkdir -p /logs/verifier
if [ $EXIT_CODE -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
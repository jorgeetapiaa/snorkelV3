#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

set +e

echo "=== Installing test dependencies ==="
if ! command -v curl >/dev/null 2>&1; then
  apt-get update && apt-get install -y curl
fi
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set."
  exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1

echo "=== Running test suite ==="
uv run pytest /tests/test_outputs.py -v -rA --tb=short

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

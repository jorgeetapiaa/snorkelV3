#!/usr/bin/env bash
mkdir -p /logs/verifier && echo 0 > /logs/verifier/reward.txt

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Set WORKDIR in Dockerfile."
    exit 1
fi

cd /app
apt-get update && apt-get install -y curl
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.3.4

uv run pytest /tests/test_outputs.py -v -rA --tb=short

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

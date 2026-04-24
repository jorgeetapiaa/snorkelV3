#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
set +e
if [ "$(pwd)" = "/" ]; then cd /tmp; fi

apt-get update -qq && apt-get install -y -qq curl
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

uv venv /tmp/.tbench-testing
source /tmp/.tbench-testing/bin/activate
uv pip install pytest==8.3.5

uv run pytest /tests/test_outputs.py -v -rA --tb=short > /logs/verifier/pytest.log 2>&1
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

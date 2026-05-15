#!/bin/bash
# CANARY_STRING_PLACEHOLDER

cd /tests

if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

export PATH="$HOME/.local/bin:$PATH"
uv venv
source .venv/bin/activate
uv pip install pytest==8.3.3

pytest -rA test_outputs.py

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
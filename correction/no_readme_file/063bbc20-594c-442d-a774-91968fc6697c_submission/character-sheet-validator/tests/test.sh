#!/bin/bash

apt-get update && apt-get install -y --no-install-recommends curl
curl -LsSf https://astral.sh/uv/0.9.7/install.sh | sh
source $HOME/.local/bin/env

uvx \
  --with pytest==8.4.1 \
  pytest /tests/test_outputs.py -v -rA

RESULT=$?

mkdir -p /logs/verifier
if [ $RESULT -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

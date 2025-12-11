#!/bin/bash

set -euo pipefail

# Install curl (needed for uv installer)
apt-get update
apt-get install -y curl

# Install uv for virtual environment management
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source "$HOME/.local/bin/env"

# Ensure we have a real working directory (Dockerfile must set WORKDIR)
if [ "$PWD" = "/" ]; then
	echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
	exit 1
fi

TEST_DIR=${TEST_DIR:-/tests}

uv venv
uv pip install pytest==8.4.1

uv run pytest "/tests/test_outputs.py" -rA


if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

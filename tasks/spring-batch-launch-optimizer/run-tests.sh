#!/bin/bash
set -e

apt-get update
apt-get install -y curl

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

# Ensure uv is on PATH
source "$HOME/.local/bin/env" || true
export PATH="$HOME/.local/bin:$PATH"

# Sanity check: WORKDIR must not be /
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set WORKDIR /app in Dockerfile."
    exit 1
fi

# Create venv for testing
uv venv .tbench-testing
# shellcheck disable=SC1091
source .tbench-testing/bin/activate

# Install test dependencies (pytest + pyyaml)
uv pip install pytest==8.4.1 pyyaml==6.0.2

# Run tests
uv run pytest "$TEST_DIR/test_outputs.py" -rA

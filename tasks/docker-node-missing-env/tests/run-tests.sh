#!/bin/bash

set -e

# Install curl if missing
if ! command -v curl &> /dev/null; then
    if command -v apt-get &> /dev/null; then
        apt-get update
        apt-get install -y curl
    fi
fi

# Install docker if missing
if ! command -v docker &> /dev/null; then
    if command -v apt-get &> /dev/null; then
        apt-get update
        apt-get install -y docker.io
    fi
fi

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

# Source uv env if it exists
if [ -f "$HOME/.local/bin/env" ]; then
    source "$HOME/.local/bin/env"
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1 requests==2.32.3

# Run the tests
uv run pytest /tests/test_outputs.py -rA

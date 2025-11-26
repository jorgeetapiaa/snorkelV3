#!/bin/bash
set -e

# Setup uv and pytest
apt-get update
apt-get install -y curl

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

# Check working directory
if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set."
  exit 1
fi

# Create virtual environment
uv venv .tbench-testing
source .tbench-testing/bin/activate

# Install test dependencies
uv pip install \
    pytest==8.4.1 \
    pytest-asyncio==0.24.0 \
    psycopg2-binary==2.9.9 \
    psutil==5.9.5 \
    pandas==2.1.0 \
    pyyaml==6.0.1

# Set TEST_DIR if not set
if [ -z "$TEST_DIR" ]; then
  TEST_DIR="tests"
fi

# Run tests
uv run pytest $TEST_DIR/test_outputs.py -rA

echo "Tests completed!"

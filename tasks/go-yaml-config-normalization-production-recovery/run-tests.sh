#!/bin/bash
set -e

# Install test-only dependencies
# - curl: needed for health check tests (HTTP requests)
# - net-tools: provides netstat for port checking
# - lsof: alternative tool for port checking
# - psmisc: provides fuser for port cleanup verification
apt-get update && apt-get install -y --no-install-recommends \
    curl \
    net-tools \
    lsof \
    psmisc \
    && rm -rf /var/lib/apt/lists/*

# Install uv if not present
if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    source $HOME/.local/bin/env
fi

# Create venv and install dependencies
uv venv /tmp/test-venv
source /tmp/test-venv/bin/activate
uv pip install pytest==8.4.1 pyyaml==6.0.2 jsonschema==4.23.0

# Run tests - TEST_DIR is set by the harness and points to the tests directory
pytest $TEST_DIR/test_outputs.py -rA

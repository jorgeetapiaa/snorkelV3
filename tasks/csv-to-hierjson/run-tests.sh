#!/bin/bash

set -euo pipefail

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Install curl if missing
if ! command -v curl >/dev/null 2>&1; then
    apt-get update -qq
    apt-get install -y -qq curl
fi

# Install uv if missing
if ! command -v uv >/dev/null 2>&1; then
    echo "Installing uv..." >&2
    curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
    source "$HOME/.local/bin/env" 2>/dev/null || export PATH="$HOME/.local/bin:$PATH"
fi

# Ensure uv is on PATH
export PATH="$HOME/.local/bin:$PATH"

# Create isolated environment for tests
VENV_PATH=".tbench-testing"
uv venv "$VENV_PATH"
source "$VENV_PATH/bin/activate"

# Install pytest
uv pip install pytest==8.4.1 >/dev/null

# Run tests
uv run pytest "${TEST_DIR}/test_outputs.py" -rA
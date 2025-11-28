#!/bin/bash

set -euo pipefail

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

if [ -z "${TEST_DIR:-}" ]; then
    echo "Error: TEST_DIR environment variable is not set."
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is required to run the tests."
    exit 1
fi

# Install curl if needed
if ! command -v curl >/dev/null 2>&1; then
    apt-get update -qq && apt-get install -y -qq curl
fi

# Install uv if not present
if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
fi

# Ensure uv is on PATH
export PATH="$HOME/.local/bin:$PATH"
if [ -f "$HOME/.local/bin/env" ]; then
    source "$HOME/.local/bin/env"
fi

VENV_DIR=".tbench-testing"
if [ -d "$VENV_DIR" ]; then
    rm -rf "$VENV_DIR"
fi

# Use --system-site-packages to reuse pandas/pyarrow from Dockerfile
uv venv --system-site-packages "$VENV_DIR"
source "$VENV_DIR/bin/activate"

# Only install pytest (pandas/pyarrow already available via system packages)
uv pip install pytest==8.4.1

pytest "$TEST_DIR/test_outputs.py" -rA
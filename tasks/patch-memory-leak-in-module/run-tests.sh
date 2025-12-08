#!/bin/bash
# CANARY_PATCH_MEMORY_LEAK_IN_MODULE
set -euo pipefail

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Install uv if not available
if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    # Add uv to PATH (it installs to $HOME/.local/bin)
    export PATH="$HOME/.local/bin:$PATH"
    # Also try to source the env file if it exists
    if [ -f "$HOME/.local/bin/env" ]; then
        source "$HOME/.local/bin/env"
    fi
fi

# Create virtual environment
uv venv .venv
source .venv/bin/activate

# Install test dependencies using uv pip (not regular pip)
uv pip install -r "${TEST_DIR:-/app/tests}/requirements.txt"

# Install npm dependencies
npm ci --no-audit --no-fund

# Run tests with -rA flag to produce short test summary info (required by parser)
# Use -v for verbose output and --tb=short for shorter tracebacks
uv run pytest -v -rA --tb=short --disable-warnings "${TEST_DIR:-/app/tests}/test_outputs.py"

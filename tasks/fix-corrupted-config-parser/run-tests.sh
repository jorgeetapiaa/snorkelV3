#!/bin/bash

set -euo pipefail

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script." >&2
    exit 1
fi

# Ensure TEST_DIR is defined
if [ -z "${TEST_DIR:-}" ]; then
    echo "TEST_DIR environment variable is not set." >&2
    exit 1
fi

# Install curl if not available (needed to install uv)
if ! command -v curl &> /dev/null; then
    apt-get update -qq
    apt-get install -y -qq curl > /dev/null 2>&1
fi

# Install uv with retry logic
if ! command -v uv &> /dev/null; then
    MAX_RETRIES=3
    RETRY_COUNT=0
    while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
        if curl -LsSf --max-time 60 https://astral.sh/uv/0.7.13/install.sh | sh; then
            break
        fi
        RETRY_COUNT=$((RETRY_COUNT + 1))
        if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
            echo "Failed to install uv, retrying ($RETRY_COUNT/$MAX_RETRIES)..." >&2
            sleep 2
        else
            echo "Failed to install uv after $MAX_RETRIES attempts" >&2
            exit 1
        fi
    done
fi

# Source the env file to add uv to PATH (installer installs to $HOME/.local/bin)
if [ -f "$HOME/.local/bin/env" ]; then
    # shellcheck source=/dev/null
    source "$HOME/.local/bin/env"
fi
export PATH="$HOME/.local/bin:$PATH"

# Create an isolated virtual environment using uv for test-only dependencies
uv venv .tbench-testing

# Activate the virtual environment
# shellcheck source=/dev/null
source .tbench-testing/bin/activate

# Install test-only dependencies with retry logic
export UV_HTTP_TIMEOUT=120
MAX_RETRIES=3
RETRY_COUNT=0
while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if uv pip install --quiet pytest pytest-timeout; then
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
        echo "Failed to install dependencies, retrying ($RETRY_COUNT/$MAX_RETRIES)..." >&2
        sleep 5
    else
        echo "Failed to install dependencies after $MAX_RETRIES attempts" >&2
        exit 1
    fi
done

# Run the test suite
uv run pytest "$TEST_DIR"/test_outputs.py -rA --timeout=10 --tb=short
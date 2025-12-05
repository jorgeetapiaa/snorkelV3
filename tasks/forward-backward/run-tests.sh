#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -euo pipefail

# Ensure we're running inside a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile." >&2
    exit 1
fi

# Validate TEST_DIR environment variable
if [ -z "${TEST_DIR:-}" ]; then
    echo "TEST_DIR environment variable is not set." >&2
    exit 1
fi

# Install curl
apt-get update -qq
apt-get install -y -qq --no-install-recommends curl > /dev/null 2>&1

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env || export PATH="$HOME/.local/bin:$PATH"

VENV_PATH=".tbench-testing"

# Create isolated virtual environment using uv
echo "Creating virtual environment..."
uv venv "$VENV_PATH" || {
    echo "Error: Failed to create virtual environment" >&2
    exit 1
}
source "$VENV_PATH/bin/activate" || {
    echo "Error: Failed to activate virtual environment" >&2
    exit 1
}

# Install test dependencies
echo "Installing test dependencies..."
uv pip install pytest==8.4.1 pytest-timeout==2.3.1 || {
    echo "Error: Failed to install pytest dependencies" >&2
    exit 1
}

# Install PyTorch CPU-only for tests
echo "Installing PyTorch..."
uv pip install --extra-index-url https://download.pytorch.org/whl/cpu \
    torch==2.5.1+cpu \
    numpy==2.1.2 || {
    echo "Error: Failed to install PyTorch" >&2
    exit 1
}

# Run pytest with verbose output to ensure test summary is visible
echo "Running pytest..."
uv run pytest "$TEST_DIR/test_outputs.py" -rA --tb=short || {
    EXIT_CODE=$?
    echo "pytest exited with code $EXIT_CODE" >&2
    exit $EXIT_CODE
}

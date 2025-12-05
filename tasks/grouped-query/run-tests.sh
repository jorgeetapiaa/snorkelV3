#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

# Install uv if not already installed (curl is pre-installed in Dockerfile)
if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
    source $HOME/.local/bin/env
elif [ -f "$HOME/.local/bin/env" ]; then
    source $HOME/.local/bin/env
fi

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Use system-site-packages to reuse PyTorch and numpy already installed in Dockerfile
# This avoids re-downloading large packages and prevents timeout issues
uv venv .tbench-testing --system-site-packages
source .tbench-testing/bin/activate

# Only install test dependencies - PyTorch and numpy are already available from Dockerfile
uv pip install pytest==8.4.1 pytest-timeout==2.3.1

# Run tests with timeout and fail-fast to avoid hanging
# -x stops on first failure, --timeout adds per-test timeout
uv run pytest $TEST_DIR/test_outputs.py -rA --tb=short -x --timeout=60
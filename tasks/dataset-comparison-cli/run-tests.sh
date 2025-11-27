#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

# Install curl
apt-get update
apt-get install -y curl

# Install uv with error handling
if ! command -v uv &> /dev/null; then
    # Try to install uv
    if curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh 2>/dev/null; then
        # Source the env file if it exists
        if [ -f "$HOME/.local/bin/env" ]; then
            source $HOME/.local/bin/env
        elif [ -f "$HOME/.cargo/env" ]; then
            source $HOME/.cargo/env
        fi
    else
        echo "Warning: Failed to install uv via curl. Using pip directly instead..."
        USE_PIP_DIRECTLY=1
    fi
fi

# Ensure uv is in PATH if it exists
export PATH="$HOME/.local/bin:$PATH"

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Test dependencies (pinned for reproducibility)
# Tests require PyYAML for parsing rules.yaml files
PYTEST_VERSION="8.4.1"
PYYAML_VERSION="6.0.1"

# Use pip directly if uv is not available
if [ "${USE_PIP_DIRECTLY:-0}" = "1" ] || ! command -v uv &> /dev/null; then
    echo "Using pip directly (uv not available)"
    # Install test dependencies with pinned versions
    pip3 install pytest==${PYTEST_VERSION} pyyaml==${PYYAML_VERSION}
    pytest $TEST_DIR/test_outputs.py -rA
else
    # Use uv as normal
    uv venv .tbench-testing
    source .tbench-testing/bin/activate
    
    # Install test dependencies with pinned versions (independent of solution dependencies)
    if ! uv pip install pytest==${PYTEST_VERSION} pyyaml==${PYYAML_VERSION}; then
        echo "Warning: uv pip install failed, falling back to pip"
        # Fallback to pip if uv fails
        pip install pytest==${PYTEST_VERSION} pyyaml==${PYYAML_VERSION}
    fi
    
    uv run pytest $TEST_DIR/test_outputs.py -rA || pytest $TEST_DIR/test_outputs.py -rA
fi


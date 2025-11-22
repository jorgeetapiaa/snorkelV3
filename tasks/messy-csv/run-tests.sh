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

# Use pip directly if uv is not available
if [ "${USE_PIP_DIRECTLY:-0}" = "1" ] || ! command -v uv &> /dev/null; then
    echo "Using pip directly (uv not available)"
    # Dependencies are already installed in Dockerfile, just install pytest if needed
    pip3 install pytest==8.4.1
    pytest $TEST_DIR/test_outputs.py -rA
else
    # Use uv as normal
    uv venv .tbench-testing
    source .tbench-testing/bin/activate
    
    # Try to install dependencies with uv, with retry and fallback
    if ! uv pip install pytest==8.4.1 pandas==2.2.3 pyarrow==18.1.0 numpy==2.1.3 datasketch==1.6.4; then
        echo "Warning: uv pip install failed, falling back to pip"
        # Fallback to pip if uv fails (scipy is a dependency of datasketch)
        pip install pytest==8.4.1 pandas==2.2.3 pyarrow==18.1.0 numpy==2.1.3 scipy datasketch==1.6.4
    fi
    
    # Install other dependencies if needed (remember, by default this is a different venv
    # than your agent's)
    
    uv run pytest $TEST_DIR/test_outputs.py -rA || pytest $TEST_DIR/test_outputs.py -rA
fi

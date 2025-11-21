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

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Ensure the local package is importable
export PYTHONPATH="/app/src:${PYTHONPATH:-}"
tree -L 2 /app
uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install -e ".[test]"  \
        colorama==0.4.6 \
        coverage==7.11.3 \
        iniconfig==2.3.0 \
        jax==0.8.0 \
        jaxlib==0.8.0 \
        numpy==2.3.4 \
        packaging==25.0 \
        pluggy==1.6.0 \
        pydantic==2.12.4 \
        pydantic_core==2.41.5 \
        Pygments==2.19.2 \
        pytest==9.0.1 \
        pytest-cov==7.0.0

# Install other dependencies if needed (remember, by default this is a different venv
# than your agent's)

uv run pytest $TEST_DIR -rA
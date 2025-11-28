#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -euo pipefail

# Install curl quietly for uv bootstrap
apt-get update -qq
apt-get install -y -qq --no-install-recommends curl > /dev/null

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source "$HOME/.local/bin/env"

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate

# Lightweight test dependencies
uv pip install pytest==8.4.1 numpy==2.1.1

# Install CPU-only PyTorch to avoid downloading CUDA runtime (saves minutes + GBs)
TORCH_CPU_INDEX_URL="https://download.pytorch.org/whl/cpu"
uv pip install --index-url "${TORCH_CPU_INDEX_URL}" torch==2.6.0

uv run pytest "$TEST_DIR/test_outputs.py" -rA
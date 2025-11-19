# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task. # # It coordinates running the agent within the defined environment, # # invokes test cases or success criteria checks, and produces structured output # # (e.g., logs or JSON summaries) that indicate task completion status. # # It must be deterministic, portable, and callable directly from the project root.
#!/bin/bash
set -euo pipefail

# Install curl
apt-get update
apt-get install -y curl

# Install uv locally
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

# Ensure uv is on PATH
export PATH="$HOME/.local/bin:$PATH"

# Default TEST_DIR:
TEST_DIR="${TEST_DIR:-/workspace/tests}"

# Safe
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

cd /workspace

# Create and activate a local venv for tests
uv venv .tbench-testing
source .tbench-testing/bin/activate

# Install pytest + requests
uv pip install pytest==8.4.1 requests==2.32.5

# Run tests
uv run pytest "$TEST_DIR/test_outputs.py" -rA

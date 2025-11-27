#!/bin/bash
set -euo pipefail

echo "[run-tests.sh] Step 1: install curl"
apt-get update
apt-get install -y curl

echo "[run-tests.sh] Step 2: install uv"
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
# Load uv into PATH
source "$HOME/.local/bin/env"

# Safety check: container should not start in root directory
if [ "$PWD" = "/" ]; then
    echo "Error: Working directory is '/'. Please set WORKDIR in the Dockerfile."
    exit 1
fi

echo "[run-tests.sh] Step 3: create test virtual environment"
uv venv .tbench-testing
source .tbench-testing/bin/activate

echo "[run-tests.sh] Step 4: install Python test dependencies"

uv pip install pytest==8.4.1


uv pip install -r /tests/requirements-test.txt

echo "[run-tests.sh] Step 5: run pytest"
uv run pytest "$TEST_DIR/test_outputs.py" -rA


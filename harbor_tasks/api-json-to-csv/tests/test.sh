#!/bin/bash

# Install curl and lsof (used to clear occupied test port)
apt-get update
apt-get install -y curl lsof

# Install uv
curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Install pytest (test-only dependency)
uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1 requests==2.31.0 flask==3.0.0

# Shared API auth key for verifier server and script execution
export API_KEY="tb-secret-key"

# Ensure the task API port is free before pytest starts its Flask fixture.
# Some agent solutions may leave a process bound to 5000.
PIDS_ON_5000="$(lsof -ti tcp:5000 || true)"
if [ -n "$PIDS_ON_5000" ]; then
  echo "Killing processes using port 5000: $PIDS_ON_5000"
  kill -9 $PIDS_ON_5000 || true
fi

# Run tests (Flask server is started by pytest fixture)
uv run pytest /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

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

# Shared API auth key for verifier server and script execution
export API_KEY="tb-secret-key"

# Ensure the task API port is free before pytest starts its Flask fixture.
# Some agent solutions may leave a process bound to 5000.
PIDS_ON_5000="$(lsof -ti tcp:5000 || true)"
if [ -n "$PIDS_ON_5000" ]; then
  echo "Killing processes using port 5000: $PIDS_ON_5000"
  kill -9 $PIDS_ON_5000 || true
fi

# Don't change anything below this line
uvx \
  -p 3.13 \
  -w pytest==8.4.1 \
  -w pytest-json-ctrf==0.3.5 \
  -w requests==2.31.0 \
  -w flask==3.0.0 \
  pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

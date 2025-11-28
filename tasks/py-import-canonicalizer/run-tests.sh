#!/bin/bash

# Set up a dedicated test environment and run the pytest suite for this task.

# Ensure curl is available.
if ! command -v curl >/dev/null 2>&1; then
  apt-get update
  apt-get install -y curl
fi

# Install uv (Python/packaging tool).
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source "$HOME/.local/bin/env"

# Sanity check: avoid running from the filesystem root.
if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
  exit 1
fi

# Create and activate an isolated virtual environment for tests.
uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1

# Run the task's tests.
uv run pytest "$TEST_DIR/test_outputs.py" -rA -v
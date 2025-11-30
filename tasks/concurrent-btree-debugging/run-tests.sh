#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.


#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.

# 1. Install uv (and curl if missing)
apt-get update && apt-get install -y curl
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env

# 2. Create an isolated virtual environment
uv venv .venv
source .venv/bin/activate

# 3. Install pytest into the virtual environment
uv pip install pytest==8.3.3

# 4. Run tests
# We ensure /app is in the python path so tests can import btree.py
export PYTHONPATH=/app:$PYTHONPATH
TEST_PATH="${TEST_DIR:-/tests}"

python3 -m pytest $TEST_PATH/test_outputs.py -rA -v
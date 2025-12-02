#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

uv venv
source .venv/bin/activate
uv pip install pytest==8.1.1 boto3==1.34.0 requests==2.31.0
export PYTHONPATH=/app:$PYTHONPATH
TEST_PATH="${TEST_DIR:-/tests}"
python3 -m pytest $TEST_PATH/test_outputs.py -rA
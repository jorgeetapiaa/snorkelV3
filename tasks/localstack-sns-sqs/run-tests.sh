#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -euo pipefail

# In the harness, this script is executed as:
#   root@...:/app# bash /tests/run-tests.sh
# The harness lays out the tests so that test_outputs.py is at /tests/test_outputs.py.
cd /tests

# Install pytest at test time (PEP 668 compatible) so it is not baked into the image.
python3 -m pip install --no-cache-dir --break-system-packages pytest==8.4.1

# Pytest is already present now.
python3 -m pytest test_outputs.py -rA

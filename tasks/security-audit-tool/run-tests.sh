#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -euo pipefail

pip3 install --break-system-packages -q pytest==8.3.4

cd /app

# Force pytest to print summary even on success
python3 -m pytest /tests/test_outputs.py -v --tb=short -rA

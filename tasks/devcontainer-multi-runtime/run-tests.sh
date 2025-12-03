#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.
#!/usr/bin/env bash
set -euo pipefail

# Ensure we're in the workspace directory inside the devcontainer
if [ "$PWD" = "/" ]; then
  cd /workspace
fi

echo "[tests] Setting up uv virtual environment for devcontainer-multi-runtime tests..."

# Create (or reuse) a local uv-managed virtual environment for tests
uv venv .venv

# Activate the environment
# shellcheck disable=SC1091
source .venv/bin/activate

echo "[tests] Running pytest for devcontainer-multi-runtime..."

# Run ONLY the task tests, and skip the heavy integration run
pytest -q /tests/test_outputs.py -rA -k 'not integration_tests_pass_against_services'

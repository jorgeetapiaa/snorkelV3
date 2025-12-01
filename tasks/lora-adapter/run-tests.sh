#!/bin/bash
set -euo pipefail

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Validate TEST_DIR
if [ -z "${TEST_DIR:-}" ]; then
    echo "Error: TEST_DIR environment variable is not set" >&2
    exit 1
fi

PYTEST_VERSION="8.4.1"
if ! python3 -c "import pytest" >/dev/null 2>&1; then
    echo "Installing pytest==${PYTEST_VERSION} into the system-wide Python environment"
    if command -v uv >/dev/null 2>&1; then
        uv pip install --system "pytest==${PYTEST_VERSION}"
    else
        python3 -m pip install --no-cache-dir "pytest==${PYTEST_VERSION}"
    fi
fi

python3 -m pytest "$TEST_DIR/test_outputs.py" -rA
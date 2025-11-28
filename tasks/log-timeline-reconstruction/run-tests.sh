#!/bin/bash

# ---------------------------------------------------------------------------
# Terminal-Bench run-tests.sh for log-timeline-reconstruction
#
# This script is called by the Terminal-Bench harness after the task solution
# has run. Its only job is to set up a clean Python test environment and run
# pytest against the task's tests.
# ---------------------------------------------------------------------------

# Basic safety: we should not be running tests with PWD=/.
# The Dockerfile is expected to set WORKDIR to something like /app.
if [ "$PWD" = "/" ]; then
    echo "Error: working directory is '/'. Please set WORKDIR /app in your Dockerfile."
    exit 1
fi

# Make sure uv is available. The base image usually ships with it, but we
# handle the case where it isn't present.
if ! command -v uv >/dev/null 2>&1; then
    echo "uv not found, installing..." >&2

    # Install curl if it's missing.
    if ! command -v curl >/dev/null 2>&1; then
        apt-get update >/dev/null 2>&1
        apt-get install -y curl >/dev/null 2>&1
    fi

    # Install uv and put it on PATH.
    curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

# Create a dedicated virtual environment for running tests only.
# This keeps any test dependencies isolated from the agent's runtime.
uv venv .tbench-testing

# Activate the venv so python/pip/uv use it.
# shellcheck disable=SC1091
source .tbench-testing/bin/activate

# Install pytest into the testing environment.
# Pin the version to keep behavior stable over time.
uv pip install pytest==8.4.1

# If you ever need extra libraries for tests, install them here as well, e.g.:
#   uv pip install somepackage==1.2.3

# Terminal-Bench sets TEST_DIR to the directory containing tests for this task.
# We run pytest against the main test file and show full result summary (-rA).
uv run pytest "$TEST_DIR/test_outputs.py" -rA

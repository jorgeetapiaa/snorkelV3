#!/bin/bash
set -e  # Exit on error
set -u  # Exit on undefined variable

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

# Ensure unbuffered output
export PYTHONUNBUFFERED=1

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script." >&2
    exit 1
fi

# Ensure TEST_DIR is defined
if [ -z "${TEST_DIR:-}" ]; then
    echo "TEST_DIR environment variable is not set." >&2
    exit 1
fi

# Install curl
apt-get update -qq
apt-get install -y -qq curl > /dev/null 2>&1

# Install uv with retry logic
MAX_RETRIES=3
RETRY_COUNT=0
while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if curl -LsSf --max-time 60 https://astral.sh/uv/0.7.13/install.sh | sh; then
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
        echo "Failed to install uv, retrying ($RETRY_COUNT/$MAX_RETRIES)..." >&2
        sleep 2
    else
        echo "Failed to install uv after $MAX_RETRIES attempts" >&2
        exit 1
    fi
done

source $HOME/.local/bin/env

uv venv .tbench-testing
source .tbench-testing/bin/activate

# Install dependencies with retry logic and increased timeout
export UV_HTTP_TIMEOUT=120
MAX_RETRIES=3
RETRY_COUNT=0
while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if uv pip install pytest==8.4.1 pandas==2.2.3 pyarrow==18.1.0 numpy==2.1.3 chardet==5.2.0; then
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
        echo "Failed to install dependencies, retrying ($RETRY_COUNT/$MAX_RETRIES)..." >&2
        sleep 5
    else
        echo "Failed to install dependencies after $MAX_RETRIES attempts" >&2
        exit 1
    fi
done

# Install other dependencies if needed (remember, by default this is a different venv
# than your agent's)

# Run pytest with unbuffered output to ensure test summary is visible
# Use uv run pytest for consistency with other tasks
# Add --tb=short to ensure summary is always printed even on errors
echo "Running pytest..."
uv run pytest "${TEST_DIR}/test_outputs.py" -rA -v --tb=short || {
    EXIT_CODE=$?
    echo "pytest exited with code $EXIT_CODE"
    exit $EXIT_CODE
}
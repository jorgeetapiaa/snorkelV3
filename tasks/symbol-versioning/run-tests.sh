#!/bin/bash
set -euo pipefail

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

# Install curl and test-only dependencies (binutils for readelf/strings, pkg-config for validation, file for binary type checking)
# Note: This script assumes a Debian/Ubuntu-based system with apt-get available
if command -v apt-get &> /dev/null; then
    apt-get update
    apt-get install -y curl binutils pkg-config file
else
    echo "Error: apt-get not found. This script requires a Debian/Ubuntu-based system." >&2
    exit 1
fi

# Install uv using the canonical installer
# Security note: This downloads and executes a script from a remote source.
# The installer is provided by the official uv project (astral.sh).
# For production use in untrusted environments, consider verifying checksums/signatures.
if ! curl -LsSf https://astral.sh/uv/install.sh | sh; then
    echo "Error: Failed to install uv. Check network connectivity and installer availability." >&2
    exit 1
fi

# Add uv to PATH (installer installs to $HOME/.local/bin)
export PATH="$HOME/.local/bin:$PATH"

# Verify uv installation succeeded
if ! uv --version &> /dev/null; then
    echo "Error: uv installation verification failed. uv --version did not succeed." >&2
    exit 1
fi

# Validate TEST_DIR is defined and non-empty
if [ -z "${TEST_DIR:-}" ]; then
    echo "Error: TEST_DIR is not defined or is empty. Please ensure TEST_DIR is set in the environment." >&2
    exit 1
fi

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script." >&2
    exit 1
fi

# Create virtual environment and install pytest
uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1

# Install other dependencies if needed (remember, by default this is a different venv
# than your agent's)

# Run pytest with -rA flag to show all test summary info (all test results)
pytest "$TEST_DIR/test_outputs.py" -rA
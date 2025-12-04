#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -e

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Install uv if not already installed
if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

# Create virtual environment and install dependencies
uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1 pandas==2.2.3

# CRITICAL: Execute the agent's script BEFORE running tests
# This ensures output files are generated for testing
echo "=========================================="
echo "Executing /app/analyze.py to generate output files..."
echo "=========================================="
if python3 /app/analyze.py; then
    echo "✅ Script executed successfully"
else
    echo "❌ Script execution failed - agent did not fix the code correctly"
    exit 1
fi

echo ""
echo "Verifying output files were created..."
if [ ! -f /app/output/results.json ]; then
    echo "❌ FAILED: /app/output/results.json was not created"
    exit 1
fi
if [ ! -f /app/logs/execution.log ]; then
    echo "❌ FAILED: /app/logs/execution.log was not created"
    exit 1
fi
echo "✅ Output files exist"
echo ""

# Run tests
echo "Running validation tests..."
uv run pytest $TEST_DIR/test_outputs.py -rA
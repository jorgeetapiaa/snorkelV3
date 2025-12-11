#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -e

echo "Starting Yarn 3 workspace validation tests..."

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Update package repositories and install curl for downloading Python
apt-get update
apt-get install -y curl python3 python3-pip python3-venv

# Create a testing virtual environment for Python (needed for pytest)
python3 -m venv .tbench-testing
source .tbench-testing/bin/activate

# Install pytest for running tests
pip install pytest==8.4.1

# Verify Node.js and Yarn are available
echo "Verifying Node.js environment..."
node --version || { echo "Node.js not found!"; exit 1; }
yarn --version || { echo "Yarn not found!"; exit 1; }

# Verify Yarn 3 and Corepack
echo "Verifying Yarn 3 installation..."
yarn_version=$(yarn --version)
if [[ ! "$yarn_version" =~ ^3\. ]]; then
    echo "Yarn 3 not detected. Found version: $yarn_version"
    exit 1
fi

echo "Environment verification completed successfully"
echo "Node.js version: $(node --version)"
echo "Yarn version: $(yarn --version)"

# Run the Python-based tests to validate workspace
echo "Running workspace validation tests..."
python -m pytest $TEST_DIR/test_outputs.py -rA -v

echo "All tests completed successfully!"
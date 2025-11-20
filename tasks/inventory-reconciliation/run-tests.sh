#!/bin/bash

# You can modify anything in this script. Just make sure it generates test output that
# is parsed by a parser (PytestParser by default).

# This boilerplate script installs uv (to manage Python) and runs pytest.

# Install curl
apt-get update
apt-get install -y curl

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

uv venv
source .venv/bin/activate
uv pip install pytest==8.4.1

# Install other dependencies if needed (remember, by default this is a different venv
# than your agent's)
uv pip install pandas numpy

# Debug: Print the TEST_DIR value
echo "Original TEST_DIR: '$TEST_DIR'"

# Convert Windows-style paths to Unix-style paths for Docker container
TEST_DIR_UNIX=$(echo "$TEST_DIR" | sed 's/\\/\//g')

echo "Converted TEST_DIR_UNIX: '$TEST_DIR_UNIX'"

# Check if the test file exists
if [ -f "$TEST_DIR_UNIX/test_outputs.py" ]; then
    echo "Test file found at: $TEST_DIR_UNIX/test_outputs.py"
else
    echo "Test file NOT found at: $TEST_DIR_UNIX/test_outputs.py"
    echo "Listing contents of TEST_DIR_UNIX:"
    ls -la "$TEST_DIR_UNIX" || echo "Directory does not exist"
fi

# Also check current directory structure
echo "Current working directory: $(pwd)"
echo "Contents of current directory:"
ls -la

# Try to find test_outputs.py anywhere
echo "Searching for test_outputs.py:"
find . -name "test_outputs.py" -type f

pytest "$TEST_DIR_UNIX/test_outputs.py" -rA
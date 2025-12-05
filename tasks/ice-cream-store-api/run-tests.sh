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


# Create venv
uv venv --python 3.10
source .venv/bin/activate

# Install test dependencies
pip install pytest==8.4.1

# Install server dependencies (needed for tests that start the server)
pip install fastapi==0.115.6 uvicorn==0.34.0 sqlalchemy==2.0.36 pydantic==2.10.4 requests==2.32.3

# Ensure solution.sh started server
sleep 3

# IMPORTANT: run tests from /tests not /app
uv run pytest $TEST_DIR/test_outputs.py -rA
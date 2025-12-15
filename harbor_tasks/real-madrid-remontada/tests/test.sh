#!/bin/bash

# install curl
apt-get update
apt-get install -y curl

# install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Set default TEST_DIR if not provided
TEST_DIR=${TEST_DIR:-/tests}

uv venv
uv pip install pytest==8.3.4 pandas==2.2.3 scikit-learn==1.6.0
uv run pytest /tests/test_outputs.py -rA


if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

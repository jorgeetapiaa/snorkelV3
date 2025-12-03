#!/bin/bash

# Install required system packages
apt-get update && apt-get install -y curl

# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

## Check working directory
#if [ "$PWD" = "/" ]; then
#    echo "Error: No working directory set."
#    exit 1
#fi

# Create isolated test environment
uv venv .tbench-testing
source .tbench-testing/bin/activate

# Install testing dependencies
uv pip install pytest==8.4.1 pandas==2.3.3 numpy==2.3.5 scipy==1.16.0

# Run tests
uv run pytest $TEST_DIR/test_outputs.py -rA
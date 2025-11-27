#!/bin/bash

set -euo pipefail

# Match the workflow of the company-analytics task: install uv, create a venv, and run pytest.
apt-get update
apt-get install -y curl

curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source "$HOME/.local/bin/env"

if [ "$PWD" = "/" ]; then
    echo "Error: WORKDIR is not set. Please set WORKDIR in the Dockerfile before running this script."
    exit 1
fi

uv venv --python 3.11
source .venv/bin/activate
uv pip install pytest==8.4.1

pytest "$TEST_DIR/test_outputs.py" -rA -v
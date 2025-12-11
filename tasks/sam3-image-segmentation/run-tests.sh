#!/bin/bash

set -e

# Install curl if missing
if ! command -v curl >/dev/null 2>&1; then
    apt-get update
    apt-get install -y curl
fi

# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

# Ensure uv is on PATH
export PATH="$HOME/.local/bin:$PATH"

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Create test virtual environment
uv venv .tbench-testing
source .tbench-testing/bin/activate

# Install test dependencies (same versions as in Dockerfile)
# First install basic test dependencies
uv pip install --no-cache-dir pytest==8.4.1 numpy==1.24.0 Pillow==10.1.0

# Install PyTorch CPU version
uv pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.1.0 torchvision==0.16.0

# Install OpenCV headless
uv pip install --no-cache-dir opencv-python-headless==4.8.1.78

# Install Segment Anything from the same commit as Dockerfile
uv pip install --no-cache-dir git+https://github.com/facebookresearch/segment-anything.git@6fdee8f2727f4506cfbbe553e23b895e27956588

# Run pytest
uv run pytest $TEST_DIR/test_outputs.py -rA

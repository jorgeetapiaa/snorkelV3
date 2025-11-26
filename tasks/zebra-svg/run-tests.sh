#!/bin/bash

# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

# Install curl and system dependencies for image processing
apt-get update
apt-get install -y curl \
    build-essential \
    libjpeg-dev \
    zlib1g-dev \
    libpng-dev \
    libcairo2-dev

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1


# Install libraries matched to Dockerfile
uv pip install --no-cache-dir \
    scikit-learn==1.5.2 \
    numpy==2.1.1 \
    Pillow==11.0.0 \
    cairosvg==2.7.1

# Install Torch CPU
uv pip install --no-cache-dir \
    torch==2.6.0 \
    torchvision==0.21.0 \
    --index-url https://download.pytorch.org/whl/cpu

# Install Transformers and ecosystem required for evaluation
uv pip install --no-cache-dir \
    transformers==4.46.1 \
    timm==1.0.11 \
    safetensors==0.4.5

# Create necessary directories expected by the test suite
mkdir -p /app/examples /app/models

# Download ImageNet labels required by the evaluator
curl -o /app/examples/imagenet_classes.txt https://raw.githubusercontent.com/pytorch/hub/master/imagenet_classes.txt

# Run tests
# Uses TEST_DIR if defined, otherwise assumes tests are in the current directory or ./tests
TEST_PATH="${TEST_DIR:-.}/test_outputs.py"
echo "Running tests at $TEST_PATH..."

uv run pytest "$TEST_PATH" -rA
#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -e

# Install curl and git
apt-get update
apt-get install -y curl git

# Install Foundry (for forge, cast, anvil)
echo "Installing Foundry..."
curl -L https://foundry.paradigm.xyz | bash
export PATH="$HOME/.foundry/bin:$PATH"
foundryup

# Install uv for Python testing
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Set up foundry project structure
cd /app

# Initialize git if not already initialized (required for forge install)
if [ ! -d ".git" ]; then
    git init
    git config user.email "test@example.com"
    git config user.name "Test User"
fi

# Create foundry.toml if it doesn't exist
if [ ! -f "foundry.toml" ]; then
    cat > foundry.toml << 'EOF'
[profile.default]
src = '.'
out = 'out'
libs = ['lib']
solc_version = '0.8.16'
evm_version = 'london'
EOF
fi

# Install forge-std dependency (pinned to specific commit for reproducibility)
if [ ! -d "lib/forge-std" ]; then
    echo "Installing forge-std..."
    forge install foundry-rs/forge-std@v1.9.4 --no-git
fi

# Build the Solidity contracts
echo "Building Solidity contracts..."
forge build --root /app || echo "Build may have warnings but continuing..."

# Set up Python testing environment
uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1

# Run the Python tests
echo "Running tests..."
uv run pytest $TEST_DIR/test_outputs.py -rA -v
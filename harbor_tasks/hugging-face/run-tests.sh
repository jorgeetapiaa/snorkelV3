#!/bin/bash
set -e  # Exit on error

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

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

# Check if torch is available in system Python first
# Try multiple Python paths that might be used by the Dockerfile
echo "Checking system Python for torch..."
if python3 -c "import torch; print('System Python has torch:', torch.__version__)" 2>&1; then
    echo "Found torch in system Python"
elif /usr/local/bin/python3 -c "import torch; print('System Python has torch:', torch.__version__)" 2>&1; then
    echo "Found torch in /usr/local/bin/python3"
else
    echo "System Python does not have torch (this is OK if Docker image needs rebuilding)"
fi

echo "Creating virtual environment with system site packages..."
uv venv .tbench-testing --system-site-packages

echo "Activating virtual environment..."
source .tbench-testing/bin/activate

echo "Current Python: $(which python)"
echo "Python version: $(python --version)"

# Install test dependencies (remember, by default this is a different venv
# than your agent's)
echo "Installing test dependencies..."
uv pip install --no-cache-dir pytest==8.4.1 certifi==2024.8.30

# Verify we're using the venv Python and torch is installed
echo "Verifying Python and PyTorch..."
echo "Python path: $(which python)"
if ! python -c "import torch; print('PyTorch', torch.__version__, 'found at', torch.__file__)" 2>&1; then
    echo "Torch not found in venv, installing CPU-only version (much smaller)..."
    # Install CPU-only version from PyTorch index - much smaller (~150MB vs 900MB)
    # Use --only-binary to force pre-built wheels and skip source builds (faster)
    # Add retry logic and increased timeout for large downloads
    export PIP_DEFAULT_TIMEOUT=300
    MAX_RETRIES=3
    RETRY_COUNT=0
    INSTALL_SUCCESS=0
    while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
        if python -m pip install --no-cache-dir --only-binary :all: --timeout=300 torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu 2>&1; then
            INSTALL_SUCCESS=1
            break
        fi
        RETRY_COUNT=$((RETRY_COUNT + 1))
        if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
            echo "Failed to install torch, retrying ($RETRY_COUNT/$MAX_RETRIES)..."
            sleep 5
        fi
    done
    
    if [ $INSTALL_SUCCESS -eq 0 ]; then
        echo "ERROR: Failed to install torch CPU-only version after $MAX_RETRIES attempts"
        echo 0 > /logs/verifier/reward.txt
        exit 1
    fi
    echo "Installing transformers and other dependencies..."
    python -m pip install --no-cache-dir transformers==4.46.3 peft==0.11.1 datasets==2.20.0 accelerate==1.1.0 tokenizers==0.20.3 certifi==2024.8.30 2>&1 || {
        echo "ERROR: Failed to install transformers/peft"
        echo 0 > /logs/verifier/reward.txt
        exit 1
    }
    # Verify again
    if ! python -c "import torch; print('PyTorch', torch.__version__, 'found at', torch.__file__)" 2>&1; then
        echo "ERROR: Failed to import torch after installation!"
        echo 0 > /logs/verifier/reward.txt
        exit 1
    fi
fi

TEST_PATH="${TEST_DIR:-/tests}"
echo "Running tests from: $TEST_PATH"
echo "Using Python: $(which python)"

# Run tests and capture exit code
TEST_EXIT_CODE=0
python -m pytest "$TEST_PATH/test_outputs.py" -rA || TEST_EXIT_CODE=$?

# Always write reward file
if [ $TEST_EXIT_CODE -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

exit $TEST_EXIT_CODE


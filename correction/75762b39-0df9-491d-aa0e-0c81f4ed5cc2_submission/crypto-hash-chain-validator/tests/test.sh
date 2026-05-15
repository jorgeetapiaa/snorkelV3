#!/bin/bash
set -euo pipefail

echo "Installing test dependencies..."

# Ensure log directory exists
mkdir -p /logs/verifier

# Use uv with pip fallback
if command -v uv >/dev/null 2>&1; then
    uv pip install --system pytest==8.4.1 pytest-json-report==1.5.0 || pip install --no-cache-dir pytest==8.4.1 pytest-json-report==1.5.0
else
    echo "uv not found, falling back to pip"
    pip install --no-cache-dir pytest==8.4.1 pytest-json-report==1.5.0
fi

echo "Running tests..."
cd /tests

# Run pytest with verbose output and all test info
python -m pytest test_outputs.py -v --tb=short -rA
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi


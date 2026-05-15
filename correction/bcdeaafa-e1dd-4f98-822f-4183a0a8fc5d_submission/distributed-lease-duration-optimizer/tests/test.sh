#!/bin/bash
# Test script for Distributed Lease Duration Optimizer

cd /app

mkdir -p /logs/verifier

echo "Running tests..."

# Install pytest (required for testing)
pip install --quiet pytest

# Run pytest with the test file
python3 -m pytest /tests/test_outputs.py -v --tb=short -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

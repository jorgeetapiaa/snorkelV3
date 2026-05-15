#!/bin/bash

cd /app 2>/dev/null || true

# Ensure output directories exist
mkdir -p /app/task_file/output_data
mkdir -p /logs/verifier

# Install test dependencies (pinned versions)
pip install --quiet pytest==8.4.1

# Run pytest
python3 -m pytest /tests/test_outputs.py -v --tb=short -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

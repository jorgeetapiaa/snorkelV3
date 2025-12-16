#!/bin/bash

set -x  # Enable debug output

echo "=========================================="
echo "TEST SCRIPT STARTING"
echo "=========================================="
echo "Current directory: $PWD"
echo "Working directory check: $PWD"

# Install curl
apt-get update
apt-get install -y curl

# Install uv
curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

echo "=========================================="
echo "CHECKING FILES BEFORE TESTS"
echo "=========================================="
echo "Checking for required files:"
ls -la /app/ || echo "WARNING: /app/ directory not found"
ls -la /app/.harness_started 2>/dev/null && echo "✓ .harness_started exists" || echo "✗ .harness_started NOT FOUND"
ls -la /app/.harness_completed 2>/dev/null && echo "✓ .harness_completed exists" || echo "✗ .harness_completed NOT FOUND"
ls -la /app/solutions.json 2>/dev/null && echo "✓ solutions.json exists" || echo "✗ solutions.json NOT FOUND"
ls -la /app/data/dictionary.txt 2>/dev/null && echo "✓ dictionary.txt exists" || echo "✗ dictionary.txt NOT FOUND"
ls -la /app/data/word_list.txt 2>/dev/null && echo "✓ word_list.txt exists" || echo "✗ word_list.txt NOT FOUND"

echo ""
echo "Contents of /app/ directory:"
ls -la /app/ 2>/dev/null || echo "Cannot list /app/"

echo ""
echo "If .harness_started exists, showing contents:"
cat /app/.harness_started 2>/dev/null || echo "Cannot read .harness_started"

echo ""
echo "If .harness_completed exists, showing first 20 lines:"
head -20 /app/.harness_completed 2>/dev/null || echo "Cannot read .harness_completed"

echo ""
echo "If solutions.json exists, showing first 50 lines:"
head -50 /app/solutions.json 2>/dev/null || echo "Cannot read solutions.json"

echo "=========================================="
echo "RUNNING TESTS"
echo "=========================================="

# Don't change anything below this line
uvx \
  -p 3.13 \
  -w pytest==8.4.1 \
  -w pytest-json-ctrf==0.3.5 \
  pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA -v

TEST_EXIT_CODE=$?

echo "=========================================="
echo "TEST EXIT CODE: $TEST_EXIT_CODE"
echo "=========================================="

if [ $TEST_EXIT_CODE -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
  echo "✓ Tests passed, reward.txt = 1"
else
  echo 0 > /logs/verifier/reward.txt
  echo "✗ Tests failed, reward.txt = 0"
fi

echo "Final reward.txt contents:"
cat /logs/verifier/reward.txt

exit $TEST_EXIT_CODE
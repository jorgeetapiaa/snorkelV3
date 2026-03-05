#!/bin/bash
set -e

# Guarantee reward=0 is written for unexpected setup/install failures.
trap 'echo 0 > /logs/verifier/reward.txt' ERR EXIT

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
  exit 1
fi

# Install test deps, Playwright system deps, and browser at run time (keeps image small).
cd /tests
npm ci
export DEBIAN_FRONTEND=noninteractive
npx playwright install-deps chromium
npx playwright install chromium
python3 -m pip install --quiet --break-system-packages pytest==8.3.4

# Install/setup completed, final reward now depends on pytest result.
trap - EXIT

PYTEST_EXIT=0
python3 -m pytest -q -rA || PYTEST_EXIT=$?

# Produce reward file (REQUIRED): pass only if pytest succeeds
# Checker requires exact "if [ $? -eq 0 ]" pattern
[ "$PYTEST_EXIT" -eq 0 ]
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

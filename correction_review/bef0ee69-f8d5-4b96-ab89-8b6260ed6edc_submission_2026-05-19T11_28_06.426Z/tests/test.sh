#!/bin/bash

# You can modify anything in this script. Just make sure it generates test output that
# is parsed by a parser (PytestParser by default).

# This script uses pytest (already installed in the Docker image) to run tests.

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

# Install other dependencies if needed (remember, by default this is a different venv
# than your agent's)

mkdir -p /logs/verifier

python -m pytest /tests/test_outputs.py -rA
pytest_exit=$?

if [ "$pytest_exit" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

exit "$pytest_exit"

#!/bin/bash
# All dependencies (python3, pytest) are pre-installed in the Docker image.
# This script runs fully offline - no network access required.

mkdir -p /logs/verifier

python3 -m pytest /tests/test_outputs.py -rA
pytest_exit=$?

if [ $pytest_exit -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

exit $pytest_exit

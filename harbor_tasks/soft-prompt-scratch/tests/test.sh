#!/bin/bash

# Script used to execute and validate the end-to-end evaluation of the task.

# Install pytest directly (torch is already in the environment)
pip install --quiet pytest==8.4.1

# Run tests and capture exit code
pytest /tests/test_outputs.py -rA
RESULT=$?

# Write reward based on test result
if [ $RESULT -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

exit $RESULT

#!/bin/bash

# Install pytest at runtime (NOT in Dockerfile)
pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

# Run solution to generate outputs
echo "Running solution..."
python3 /solution/solution.py /workspace/eeg_data.csv --output-dir /output

# Run pytest with CTRF output and -rA flag
echo "Running tests..."
python3 -m pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi


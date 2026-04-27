#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
set -e
pip install --quiet pytest==8.3.4 pytest-json-report==1.5.0
trap - ERR EXIT
set +e
cd /tests
python3 -m pytest test_outputs.py -v -rA --tb=short \
  --json-report --json-report-file=/logs/verifier/test_report.json \
  > /logs/verifier/test_output.log 2>&1
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

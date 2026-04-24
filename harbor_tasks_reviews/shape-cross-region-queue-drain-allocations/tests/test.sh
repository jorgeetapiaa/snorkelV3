#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
set -e
apt-get update -qq && apt-get install -y -qq curl > /dev/null 2>&1
curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh > /dev/null 2>&1
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
uv pip install --system pytest==8.4.1 pytest-json-report==1.5.0 > /dev/null 2>&1
trap - ERR EXIT
set +e
cd /tests
python -m pytest test_outputs.py -v -rA --tb=short \
  --json-report --json-report-file=/logs/verifier/test_report.json \
  > /logs/verifier/test_output.log 2>&1
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

#!/usr/bin/env bash
mkdir -p /logs/verifier /logs/test-results
echo 0 > /logs/verifier/reward.txt
set -e

cd /app/task_file/src
go build -o /tmp/mlmetrics .
# Binary always executes and overwrites output_data/metrics.json — hardcoding the output file does not bypass the test
/tmp/mlmetrics

trap - ERR EXIT
apt-get -o DPkg::Lock::Timeout=60 update -qq && apt-get -o DPkg::Lock::Timeout=60 install -y -qq python3 python3-pip
pip3 install --quiet --break-system-packages pytest==8.3.4
set +e
pytest /tests/test_m1.py -rA -v
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

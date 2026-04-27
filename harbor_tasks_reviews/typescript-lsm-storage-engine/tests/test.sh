#!/bin/bash
echo 0 > /logs/verifier/reward.txt

apt-get update -qq && apt-get install -y --no-install-recommends python3 python3-pip >/dev/null

if [ "$PWD" = "/" ]; then
  echo "Error: running from root"
  exit 1
fi

python3 -m pip install --quiet --break-system-packages pytest==8.3.4 requests==2.31.0 pytest-json-ctrf==0.3.5

set +e
python3 -m pytest /tests/test_outputs.py -v --tb=short -rA --ctrf /logs/verifier/ctrf.json
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

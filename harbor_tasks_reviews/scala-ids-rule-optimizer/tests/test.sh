#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

set -e
apt-get update -qq && apt-get install -y -qq curl > /dev/null 2>&1
curl -LsSf https://astral.sh/uv/0.6.6/install.sh | sh > /dev/null 2>&1
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
uv pip install --system pytest==8.3.4 pytest-json-ctrf==0.4.1 > /dev/null 2>&1
trap - ERR EXIT
set +e

cd /tests
python -m pytest test_m1.py test_m2.py test_m3.py -v -rA --tb=short \
  --ctrf /logs/verifier/ctrf.json \
  > /logs/verifier/test_output.log 2>&1

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

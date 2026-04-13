#!/bin/bash
set -euo pipefail

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Set WORKDIR in Dockerfile."
    exit 1
fi

mkdir -p /logs/verifier

trap 'if [ ! -f /logs/verifier/reward.txt ]; then echo 0 > /logs/verifier/reward.txt; fi' EXIT

WORKDIR="/app/task_file"

apt-get update -qq && apt-get install -y -qq --no-install-recommends lsof

curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

uv venv /tmp/.tbench-testing
source /tmp/.tbench-testing/bin/activate
uv pip install requests==2.32.3 pytest==8.4.1

cd "$WORKDIR"

kill $(lsof -t -i:4567) 2>/dev/null || true
sleep 1

rm -f payroll.db
go run ./cmd/seed/

go build -o payroll-server .

./payroll-server &
SERVER_PID=$!

trap 'kill $SERVER_PID 2>/dev/null || true; if [ ! -f /logs/verifier/reward.txt ]; then echo 0 > /logs/verifier/reward.txt; fi' EXIT

for i in $(seq 1 30); do
  curl -sf http://localhost:4567/health > /dev/null 2>&1 && break
  sleep 1
done

cd /tests
set +e
uv run pytest test_outputs.py -v -rA --tb=short 2>&1

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

#!/bin/bash
set -o pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

if [ "$PWD" = "/" ]; then
    cd /app
fi

cleanup() { kill "$SERVER_PID" 2>/dev/null || true; }
trap cleanup EXIT

DATABASE_URL="file:/app/data/booking.db" /app/node_modules/.bin/tsx /app/server.ts &
SERVER_PID=$!

for j in $(seq 1 30); do
  if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:3000/health')" > /dev/null 2>&1; then break; fi
  sleep 1
done

pytest --ctrf /logs/verifier/ctrf.json /tests/test_m1.py -rA -v

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

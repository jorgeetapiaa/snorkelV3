#!/bin/bash

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

# Install curl and uv
apt-get update -qq && apt-get install -y -qq curl ca-certificates 2>/dev/null || true
curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh
source "$HOME/.local/bin/env"

# Start the C++ server
/app/start.sh &
SERVER_PID=$!

# Kill server on exit
trap "kill $SERVER_PID 2>/dev/null || true" EXIT

# Wait for server to become ready
MAX_TRIES=40
READY=0
for i in $(seq 1 $MAX_TRIES); do
    STATUS=$(curl -s -o /dev/null -w "%{http_code}" --max-time 2 http://localhost:8080/health 2>/dev/null)
    if [ "$STATUS" = "200" ]; then
        echo "Server ready after ${i}s"
        READY=1
        break
    fi
    sleep 1
done

if [ $READY -eq 0 ]; then
    echo "ERROR: C++ server did not start within ${MAX_TRIES}s"
    kill $SERVER_PID 2>/dev/null || true
    echo 0 > /logs/verifier/reward.txt
    exit 1
fi

uvx -p 3.12 -w pytest==8.4.1 -w pytest-json-ctrf==0.3.5 -w requests==2.32.3 \
    pytest -rA --ctrf /logs/verifier/ctrf.json \
    /tests/test_m1.py /tests/test_m2.py /tests/test_m3.py

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi


#!/bin/bash

mkdir -p /logs/verifier

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set."
    exit 1
fi

cd /app

SERVER_PID=""
trap 'kill $SERVER_PID 2>/dev/null || true; wait $SERVER_PID 2>/dev/null || true' EXIT

# Install curl if not present
apt-get update -qq && apt-get install -y -qq curl > /dev/null 2>&1

# Rebuild the server
go build -o server .
if [ $? -ne 0 ]; then
    echo "Build failed"
    echo 0 > /logs/verifier/reward.txt
    exit 0
fi

# Start server in background
./server &
SERVER_PID=$!

# Wait for server to be ready
for i in $(seq 1 30); do
    if curl -sf http://localhost:8080/products > /dev/null 2>&1; then
        break
    fi
    sleep 0.5
done

if ! curl -sf http://localhost:8080/products > /dev/null 2>&1; then
    echo "ERROR: Server failed to start"
    kill $SERVER_PID 2>/dev/null || true
    echo 0 > /logs/verifier/reward.txt
    exit 0
fi

# Install test dependencies
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1 requests==2.32.3

# Run tests
uv run pytest /tests/test_outputs.py -v -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

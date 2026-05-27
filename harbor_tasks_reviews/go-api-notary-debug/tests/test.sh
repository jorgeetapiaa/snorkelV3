#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
export PATH="/opt/verifier-venv/bin:$PATH"

SERVER_PID=""
cleanup() {
    if [ -n "$SERVER_PID" ]; then
        kill "$SERVER_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

rm -f /app/notary.db
cd /app/src
if ! go build -o /app/server . 2>&1 | tee /logs/verifier/build.log; then
    echo "Build failed (continuing so pytest can report what is reachable)"
fi

fuser -k 8080/tcp > /dev/null 2>&1 || true
sleep 1

if [ -x /app/server ]; then
    /app/server > /logs/verifier/server.log 2>&1 &
    SERVER_PID=$!
    for i in $(seq 1 15); do
        if curl -fsS http://localhost:8080/api/health > /dev/null 2>&1; then
            break
        fi
        sleep 1
    done
fi

cd /tests
python3 -m pytest test_outputs.py -v -rA --tb=short 2>&1 | tee /logs/verifier/pytest.log

if [ $? -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi

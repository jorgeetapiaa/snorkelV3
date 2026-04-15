#!/usr/bin/env bash
set -uo pipefail

echo "=== Coworking Space API Test Suite ==="

# Install test dependencies
python3 -m pip install --break-system-packages --quiet pytest requests 2>/dev/null || true

# Kill any running server, reset DB, start fresh
pkill -f "server.js" 2>/dev/null || true
pkill -f "node" 2>/dev/null || true
sleep 1
rm -f /app/data/coworking.db
mkdir -p /app/data /logs/verifier

cd /app
nohup node server.js > /app/server.log 2>&1 &

# Wait for API
echo "Waiting for API..."
for i in $(seq 1 30); do
  if (echo >/dev/tcp/localhost/3000) 2>/dev/null; then
    echo "API ready"
    break
  fi
  sleep 1
done

# Run tests
python3 -m pytest /tests/test_api.py -v --tb=short -rA 2>&1 | tee /tmp/pytest_out.txt
PYTEST_RC=${PIPESTATUS[0]}

(exit $PYTEST_RC)
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

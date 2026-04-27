#!/usr/bin/env bash
set -euo pipefail

if [ -f /tmp/server.pid ]; then
  kill "$(cat /tmp/server.pid)" 2>/dev/null || true
  rm -f /tmp/server.pid
fi
sleep 1

cp /solution/src/*.ts /app/src/

find /app/src -name "*.ts" -exec touch {} +

mkdir -p /tmp/lsmdb/L0 /tmp/lsmdb/L1 /tmp/lsmdb/L2 /tmp/lsmdb/L3

cd /app
npm run build 2>&1

nohup node dist/index.js > /tmp/server.log 2>&1 &
echo $! > /tmp/server.pid

for i in $(seq 1 30); do
  if node -e "require('http').get('http://localhost:3000/stats', r => process.exit(r.statusCode === 200 ? 0 : 1)).on('error', () => process.exit(1));" 2>/dev/null; then
    echo "Server started (pid $(cat /tmp/server.pid))"
    exit 0
  fi
  sleep 1
done

echo "Server failed to start"
cat /tmp/server.log
exit 1

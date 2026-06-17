#!/bin/sh
set -eu

MONGO_PORT="${MONGODB_PORT:-27017}"
MONGO_DATA_DIR="${MONGO_DATA_DIR:-/data/db}"
MONGO_LOG_FILE="${MONGO_LOG_FILE:-/var/log/mongodb/mongod.log}"

mkdir -p "$MONGO_DATA_DIR" "$(dirname "$MONGO_LOG_FILE")"

if ! pgrep -f start-memory-mongo.mjs >/dev/null 2>&1; then
  MONGODB_PORT="$MONGO_PORT" MONGO_DATA_DIR="$MONGO_DATA_DIR" \
    node /app/scripts/start-memory-mongo.mjs >"$MONGO_LOG_FILE" 2>&1 &

  for _ in $(seq 1 80); do
    if node -e "import net from 'node:net'; const socket = net.connect($MONGO_PORT, '127.0.0.1'); socket.on('connect', () => process.exit(0)); socket.on('error', () => process.exit(1)); setTimeout(() => process.exit(1), 250);" >/dev/null 2>&1; then
      break
    fi
    sleep 0.25
  done
fi

exec "$@"

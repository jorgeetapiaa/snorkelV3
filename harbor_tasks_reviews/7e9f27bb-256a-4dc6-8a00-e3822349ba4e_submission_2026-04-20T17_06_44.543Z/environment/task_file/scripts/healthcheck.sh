#!/bin/bash
# Health check for kvstore server
HOST="${1:-127.0.0.1}"
PORT="${2:-6380}"

response=$(echo -e '*1\r\n$4\r\nPING\r\n' | nc -w 2 "$HOST" "$PORT" 2>/dev/null)

if echo "$response" | grep -q "PONG"; then
    echo "OK: server is healthy"
    exit 0
else
    echo "FAIL: server not responding on $HOST:$PORT"
    exit 1
fi

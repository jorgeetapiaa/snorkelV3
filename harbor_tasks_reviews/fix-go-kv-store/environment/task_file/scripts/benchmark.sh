#!/bin/bash
# Simple benchmark for kvstore
set -euo pipefail

HOST="${1:-127.0.0.1}"
PORT="${2:-6380}"
CLI="/app/bin/kvstore-cli"
N="${3:-1000}"

echo "Running benchmark: $N SET + GET operations"

START=$(date +%s%N)
for i in $(seq 1 "$N"); do
    $CLI -h "$HOST" -p "$PORT" SET "bench:key:$i" "value_$i" > /dev/null
done
MID=$(date +%s%N)
for i in $(seq 1 "$N"); do
    $CLI -h "$HOST" -p "$PORT" GET "bench:key:$i" > /dev/null
done
END=$(date +%s%N)

SET_MS=$(( (MID - START) / 1000000 ))
GET_MS=$(( (END - MID) / 1000000 ))

echo "SET: ${SET_MS}ms for $N ops ($(( N * 1000 / (SET_MS + 1) )) ops/sec)"
echo "GET: ${GET_MS}ms for $N ops ($(( N * 1000 / (GET_MS + 1) )) ops/sec)"

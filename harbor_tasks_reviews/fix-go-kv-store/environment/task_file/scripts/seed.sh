#!/bin/bash
# Seed the KV store with sample data for testing
set -euo pipefail

HOST="${1:-127.0.0.1}"
PORT="${2:-6380}"
CLI="/app/bin/kvstore-cli"

echo "Seeding data to $HOST:$PORT..."

$CLI -h "$HOST" -p "$PORT" SET user:1:name "Alice"
$CLI -h "$HOST" -p "$PORT" SET user:1:email "alice@example.com"
$CLI -h "$HOST" -p "$PORT" SET user:2:name "Bob"
$CLI -h "$HOST" -p "$PORT" SET user:2:email "bob@example.com"
$CLI -h "$HOST" -p "$PORT" SET counter:visits "0"
$CLI -h "$HOST" -p "$PORT" SET config:app:version "1.2.3"
$CLI -h "$HOST" -p "$PORT" SET session:abc123 "active" EX 3600

echo "Seeded 7 keys."

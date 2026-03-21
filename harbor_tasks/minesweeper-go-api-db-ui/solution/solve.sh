#!/bin/bash
set -e
mkdir -p /app /app/data /app/output

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -r "$SOLUTION_DIR/engine" "$SOLUTION_DIR/db" "$SOLUTION_DIR/cmd" /app/
cp "$SOLUTION_DIR/go.mod" /app/

cd /app
go mod tidy
go build -o /app/server ./cmd/server
go build -o /app/game-tui ./cmd/tui

# M4 omitted for now (long-running 500-game evaluation)
echo "Solution complete (M1-M3 only)"

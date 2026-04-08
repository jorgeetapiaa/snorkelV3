#!/bin/bash
set -e
mkdir -p /app/src/main/java/com/battleship /app/scripts /app/ui

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp "$SOLUTION_DIR/pom.xml" /app/
cp "$SOLUTION_DIR/Makefile" /app/
cp "$SOLUTION_DIR/scripts/server" /app/scripts/
cp "$SOLUTION_DIR/scripts/game-cli" /app/scripts/
cp -r "$SOLUTION_DIR/src/main/java/com/battleship/"*.java /app/src/main/java/com/battleship/
cp "$SOLUTION_DIR/ui/index.html" /app/ui/

cd /app
make clean || true
make all

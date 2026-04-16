#!/bin/bash
set -e
mkdir -p /app /app/data /app/output /app/src /app/ui

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp "$SOLUTION_DIR/Makefile" /app/
cp "$SOLUTION_DIR"/src/*.hpp "$SOLUTION_DIR"/src/*.cpp /app/src/
cp "$SOLUTION_DIR"/ui/index.html /app/ui/

cd /app
make clean || true
make all

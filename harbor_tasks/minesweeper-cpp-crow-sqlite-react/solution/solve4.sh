#!/bin/bash
set -euo pipefail

mkdir -p /app /app/output /app/src

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SOLUTION_DIR/Makefile" /app/
cp "$SOLUTION_DIR/src/demo.cpp" /app/src/

cd /app
make demo

echo "Solution complete (M4)"

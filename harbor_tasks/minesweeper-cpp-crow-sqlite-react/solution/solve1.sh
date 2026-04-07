#!/bin/bash
set -euo pipefail

mkdir -p /app /app/data /app/output /app/src

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SOLUTION_DIR/Makefile" /app/
cp "$SOLUTION_DIR/src/types.hpp" "$SOLUTION_DIR/src/engine.hpp" "$SOLUTION_DIR/src/engine.cpp" \
   "$SOLUTION_DIR/src/db.hpp" "$SOLUTION_DIR/src/db.cpp" "$SOLUTION_DIR/src/server.cpp" /app/src/

cd /app
make server

echo "Solution complete (M1)"

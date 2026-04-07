#!/bin/bash
set -euo pipefail

mkdir -p /app /app/data /app/output /app/src

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SOLUTION_DIR/server.py" "$SOLUTION_DIR/engine.py" "$SOLUTION_DIR/db.py" "$SOLUTION_DIR/requirements.txt" /app/
cp "$SOLUTION_DIR/package.json" "$SOLUTION_DIR/package-lock.json" "$SOLUTION_DIR/tsconfig.json" /app/
cp "$SOLUTION_DIR/src/demo.ts" /app/src/

cd /app
pip install -r requirements.txt
npm ci

echo "Solution complete (M1)"

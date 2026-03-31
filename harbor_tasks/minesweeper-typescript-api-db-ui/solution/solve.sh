#!/bin/bash
set -e
mkdir -p /app /app/data /app/output

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -r "$SOLUTION_DIR/src" "$SOLUTION_DIR/ui" /app/
cp "$SOLUTION_DIR/package.json" "$SOLUTION_DIR/tsconfig.json" "$SOLUTION_DIR/server.js" "$SOLUTION_DIR/demo.js" /app/

cd /app
npm install
npm --prefix /app/ui install
npm run build

echo "Solution complete (M1-M4)"

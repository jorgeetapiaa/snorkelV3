#!/bin/bash
set -euo pipefail

mkdir -p /app /app/output /app/src

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SOLUTION_DIR/demo.js" /app/
cp "$SOLUTION_DIR/src/demo.ts" /app/src/

cd /app
npx tsc -p tsconfig.json

echo "Solution complete (M4)"

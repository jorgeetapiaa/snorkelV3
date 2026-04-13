#!/bin/bash
set -euo pipefail

mkdir -p /app /app/data /app/output /app/src

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SOLUTION_DIR/package.json" "$SOLUTION_DIR/package-lock.json" "$SOLUTION_DIR/tsconfig.json" /app/
cp "$SOLUTION_DIR/server.js" /app/
cp "$SOLUTION_DIR/src/app.module.ts" "$SOLUTION_DIR/src/db.ts" "$SOLUTION_DIR/src/engine.ts" "$SOLUTION_DIR/src/games.controller.ts" "$SOLUTION_DIR/src/health.controller.ts" "$SOLUTION_DIR/src/server.ts" "$SOLUTION_DIR/src/types.ts" /app/src/

cd /app
npm ci
npm run build:server

echo "Solution complete (M1)"

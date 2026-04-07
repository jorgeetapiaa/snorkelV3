#!/bin/bash
set -euo pipefail

mkdir -p /app

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SOLUTION_DIR/server.py" "$SOLUTION_DIR/engine.py" "$SOLUTION_DIR/db.py" /app/

echo "Solution complete (M2)"

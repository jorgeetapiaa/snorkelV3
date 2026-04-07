#!/bin/bash
set -euo pipefail

mkdir -p /app/ui

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp -r "$SOLUTION_DIR/ui/." /app/ui/

cd /app
npm --prefix /app/ui ci
npm --prefix /app/ui run build

echo "Solution complete (M3)"

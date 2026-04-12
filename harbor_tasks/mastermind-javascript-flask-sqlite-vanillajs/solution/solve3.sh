#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp "$SCRIPT_DIR/static-patches/app.js" /app/static/js/app.js
cp "$SCRIPT_DIR/static-patches/game-api.js" /app/static/js/game-api.js

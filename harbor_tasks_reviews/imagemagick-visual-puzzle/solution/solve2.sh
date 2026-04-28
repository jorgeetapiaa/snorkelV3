#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp "$SCRIPT_DIR/fixes/src/server.js" /app/src/server.js
cp "$SCRIPT_DIR/fixes/public/app.js" /app/public/app.js

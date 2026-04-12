#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p /app/data /app/output
cp "$SCRIPT_DIR/game_engine.py" /app/game_engine.py
cp "$SCRIPT_DIR/server.py" /app/server.py

#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
install -D -m 0644 "$SCRIPT_DIR/patches/matrixlib/planner.py" "/app/matrixlib/planner.py"

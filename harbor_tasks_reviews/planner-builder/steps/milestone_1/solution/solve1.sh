#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
install -D -m 0644 "$SCRIPT_DIR/patches/matrixlib/common.py" "/app/matrixlib/common.py"
install -D -m 0644 "$SCRIPT_DIR/patches/matrixlib/policy.py" "/app/matrixlib/policy.py"
install -D -m 0644 "$SCRIPT_DIR/patches/matrixlib/inventory.py" "/app/matrixlib/inventory.py"

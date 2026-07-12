#!/usr/bin/env bash
set -euo pipefail
SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd /app
echo "[oracle] applying implementation"
python3 "$SOLUTION_DIR/apply_fixes.py"
echo "[oracle] building cpp jni"
bash /app/cpp/build_cpp.sh
echo "[oracle] compiling java"
bash /app/java/compile.sh

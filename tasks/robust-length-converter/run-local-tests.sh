#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

cd "$ROOT_DIR"

# Normalize line endings (best-effort)
if command -v dos2unix >/dev/null 2>&1; then
  dos2unix run-tests.sh solution.sh || true
else
  sed -i 's/\r$//' run-tests.sh || true
  sed -i 's/\r$//' solution.sh || true
fi

export PYTHONPATH="$ROOT_DIR:${PYTHONPATH:-}"

pytest -q tests/test_outputs.py

exit $?


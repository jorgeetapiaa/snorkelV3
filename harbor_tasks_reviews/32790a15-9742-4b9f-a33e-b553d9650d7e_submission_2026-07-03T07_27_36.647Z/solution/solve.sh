#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
PATCH="${SCRIPT_DIR}/fixed"
DEST="/app/src"

cd /app

for file in engine.cpp report.cpp; do
  src="${PATCH}/${file}"
  if [[ ! -f "${src}" ]]; then
    echo "missing oracle source: ${src}" >&2
    exit 1
  fi
  cp "${src}" "${DEST}/${file}"
done

cmake --build /app/build --target dpalloc --clean-first
test -x /app/build/dpalloc

#!/usr/bin/env bash
set -euo pipefail
for bin in jws-ingest jws-export; do
  test -x "/app/bin/${bin}" || { echo "missing /app/bin/${bin}" >&2; exit 1; }
done

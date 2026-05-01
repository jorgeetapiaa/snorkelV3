#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p /app/bin /app/src /app/out
cp "$SCRIPT_DIR/src/drainage_cli.nim" /app/src/drainage_cli.nim
nim c -d:release --hints:off --warnings:off --out:/app/bin/drainage-cli /app/src/drainage_cli.nim
/app/bin/drainage-cli load

#!/usr/bin/env bash
# Oracle solution for milestone 3: Persist to SQLite and export CSV.

set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/solve1.sh"

#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"$SCRIPT_DIR/solve1.sh"
"$SCRIPT_DIR/solve2.sh"
"$SCRIPT_DIR/solve3.sh"

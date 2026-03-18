#!/usr/bin/env bash
# Oracle solution for milestone 3: exports a CSV file.
# The TypeScript from solve1 already includes full CSV output and error handling.

set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/solve1.sh"

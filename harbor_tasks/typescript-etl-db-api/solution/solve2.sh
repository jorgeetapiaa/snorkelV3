#!/usr/bin/env bash
# Oracle solution for milestone 2: Retrieve and Parse Data.
# The TypeScript from solve1 already includes full pagination, retry, and deduplication.

set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/solve1.sh"

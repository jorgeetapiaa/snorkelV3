#!/usr/bin/env bash
# Oracle solution for milestone 2: Retrieve and Parse Data.
# The Java from milestone 1 already includes full pagination, retry, and deduplication.

set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOLUTION_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
bash "$SOLUTION_ROOT/milestone_1/solve.sh"

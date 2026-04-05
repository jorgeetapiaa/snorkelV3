#!/usr/bin/env bash
# Run milestone solutions in order.

set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/milestone_1/solve.sh"
bash "$SCRIPT_DIR/milestone_2/solve.sh"
bash "$SCRIPT_DIR/milestone_3/solve.sh"

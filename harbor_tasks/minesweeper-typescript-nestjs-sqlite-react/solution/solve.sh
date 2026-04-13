#!/bin/bash
set -euo pipefail

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

bash "$SOLUTION_DIR/solve1.sh"
bash "$SOLUTION_DIR/solve2.sh"
bash "$SOLUTION_DIR/solve3.sh"
bash "$SOLUTION_DIR/solve4.sh"

echo "Solution complete (M1-M4)"

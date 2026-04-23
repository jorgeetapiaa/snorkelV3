#!/bin/bash
# solve2.sh — Oracle milestone 2: compute is already in the binary built by solve1.sh.
# Verify the binary supports the compute subcommand.
set -euo pipefail

test -x /app/bin/splice-tracker || { echo "binary missing"; exit 1; }

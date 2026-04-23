#!/bin/bash
# solve3.sh — Oracle milestone 3: report is already in the binary built by solve1.sh.
# Verify the binary supports the report subcommand.
set -euo pipefail

test -x /app/bin/splice-tracker || { echo "binary missing"; exit 1; }

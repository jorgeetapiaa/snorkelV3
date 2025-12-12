#!/bin/sh
set -eu

# Note: this baseline is intentionally flawed for the benchmark:
# cp -a preserves symlinks/perms but typically does NOT preserve hardlink relationships.

SRC="/opt/labyrinth/source"
DST="/app/labyrinth"

# Clean destination if it exists
rm -rf "$DST"
mkdir -p /app

# Naive copy
cp -a "$SRC" "$DST"

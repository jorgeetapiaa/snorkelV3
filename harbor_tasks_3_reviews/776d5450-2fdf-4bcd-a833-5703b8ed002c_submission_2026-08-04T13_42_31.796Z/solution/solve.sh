#!/usr/bin/env bash
set -euo pipefail

# Cheap look first: confirm the layout the docs promise is actually there.
ls /app/traces | head -n 3
ls /app/reference/traces /app/reference/reports | head -n 6
sed -n '1,40p' /app/docs/trace-format.md >/dev/null

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# The tool source has to live at /app/ropegate, since the sister line will
# rebuild it from there with the fixed command.
mkdir -p /app/ropegate
cp "$here"/ropegate/go.mod "$here"/ropegate/main.go /app/ropegate/

# Build with that same fixed command: offline, stdlib only.
cd /app/ropegate
export GOPROXY=off GOFLAGS= CGO_ENABLED=0
go build -o /tmp/ropegate ./...

# The budget is a published fact in the bulletin, not something we choose.
budget="$(sed -n 's/^Breakout budget for this maintenance window: \([0-9]\+\)$/\1/p' /app/docs/maintenance-bulletin.md)"
test -n "$budget"

/tmp/ropegate -traces /app/traces -reference /app/reference -budget "$budget" -out /app/dispositions.tsv

wc -l /app/dispositions.tsv
grep -c "flag$" /app/dispositions.tsv || true

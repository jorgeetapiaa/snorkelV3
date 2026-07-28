#!/usr/bin/env bash
# The nightly IPv6 address-plan audit.
set -euo pipefail

DATA=/app/data
mkdir -p /output

ip6plan audit \
    -plan "$DATA/plan.json" \
    -hosts "$DATA/hosts.csv" \
    -out /output/audit.json

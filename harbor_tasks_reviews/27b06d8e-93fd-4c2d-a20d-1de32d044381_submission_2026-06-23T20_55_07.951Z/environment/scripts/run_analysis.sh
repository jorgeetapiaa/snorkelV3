#!/bin/bash
set -e
cd /app
cargo build --release 2>/dev/null
mkdir -p /app/output
/app/target/release/kernel-bypass-overhead \
    --input /app/data/io_profile.json \
    --config /app/config \
    --output /app/output/bypass_report.json
echo "Analysis complete. Report at /app/output/bypass_report.json"

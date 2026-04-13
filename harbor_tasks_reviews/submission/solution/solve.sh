#!/usr/bin/env bash
set -euo pipefail

# The format spec at /app/docs/format.md documents that the archive uses
# CRC-32C (Castagnoli polynomial 0x1EDC6F41, bit-reversed 0x82F63B78).
# The current code in src/crc/table.rs uses the IEEE polynomial 0xEDB88320.
# Fix: replace the polynomial constant with the Castagnoli value.

sed -i 's/0xEDB8_8320/0x82F6_3B78/' /app/src/crc/table.rs

# Rebuild the project
cd /app
cargo build --release 2>&1

# Copy binary to expected location
cp /app/target/release/crc-verifier /app/crc-verifier

# Run the verifier to produce results
/app/crc-verifier --archive /app/data/test.archive --output /app/data/results.json

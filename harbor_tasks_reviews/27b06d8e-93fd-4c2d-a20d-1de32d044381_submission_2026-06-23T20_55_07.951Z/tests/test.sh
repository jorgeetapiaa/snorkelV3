#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

echo "51917764ea468aa48a0bda70618210209ff5e3113f91d078436552279a1e77ca  /app/data/io_profile.json" | sha256sum -c --quiet 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Input data integrity check failed"
    exit 0
fi

echo "ef3f39874407a02627d1a9568722ea0f2d248f80e514cf798a3c1c373eca13ff  /app/config/settings.toml" | sha256sum -c --quiet 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Config integrity check failed"
    exit 0
fi

cd /app && cargo build --release 2>&1
if [ $? -ne 0 ]; then
    echo "Build failed"
    exit 0
fi

mkdir -p /app/output
/app/target/release/kernel-bypass-overhead \
    --input /app/data/io_profile.json \
    --config /app/config \
    --output /app/output/bypass_report.json || true

pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -v -rA

if [ $? -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi

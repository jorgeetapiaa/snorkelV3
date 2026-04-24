#!/usr/bin/env bash
set -euo pipefail
bash /solution/solve2.sh
mkdir -p /app/src/metrics
cp /solution/reference_app/src/metrics/RequestRecord.kt /app/src/metrics/RequestRecord.kt
cp /solution/reference_app/src/metrics/Metrics.kt /app/src/metrics/Metrics.kt
cp /solution/reference_app/src/metrics/MetricsHandler.kt /app/src/metrics/MetricsHandler.kt
cp /solution/reference_app/src/Main_m3.kt /app/src/Main.kt
cp /solution/reference_app/src/AdminCli_m3.kt /app/src/AdminCli.kt
/app/build.sh
echo "Milestone 3 complete"

#!/bin/bash
set -euo pipefail
cd /app
find src/main/java -name '*.java' | wc -l | awk '{ if ($1 < 20) exit 1; else exit 0 }'

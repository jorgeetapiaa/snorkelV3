#!/usr/bin/env bash
set -euo pipefail
bash /solution/solve1.sh
cp /solution/reference_app/src/users/UserHandler.kt /app/src/users/UserHandler.kt
cp /solution/reference_app/src/Main_m2.kt /app/src/Main.kt
/app/build.sh
echo "Milestone 2 complete"

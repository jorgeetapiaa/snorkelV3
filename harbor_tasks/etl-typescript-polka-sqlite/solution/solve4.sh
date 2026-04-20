#!/usr/bin/env bash
# Oracle solution for milestone 4: wire the React UI to the Polka CSV endpoint.

set -euo pipefail

CONFIG_FILE="/app/ui/src/config.ts"
TARGET_URL="http://127.0.0.1:5000/api/user-activity.csv"

cat > "$CONFIG_FILE" <<EOF
export const CSV_URL = "${TARGET_URL}";
EOF

npm --prefix /app/ui run build

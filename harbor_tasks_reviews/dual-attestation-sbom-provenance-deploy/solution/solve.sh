#!/bin/bash
set -euo pipefail
SOLUTION_DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p /app /app/build_output /app/deployed
cp "$SOLUTION_DIR/verifier.py" /app/verifier.py
cp "$SOLUTION_DIR/deploy.sh" /app/deploy.sh
cp "$SOLUTION_DIR/receipt_verifier.py" /app/receipt_verifier.py
cp "$SOLUTION_DIR/audit_trail_verifier.py" /app/audit_trail_verifier.py
chmod +x /app/verifier.py /app/deploy.sh /app/receipt_verifier.py /app/audit_trail_verifier.py
python3 /app/verifier.py
bash /app/deploy.sh

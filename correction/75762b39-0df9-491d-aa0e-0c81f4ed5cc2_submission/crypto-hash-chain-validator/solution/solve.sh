#!/bin/bash
# CANARY_STRING_PLACEHOLDER_CRYPTO_VALIDATOR_2025

set -euo pipefail

cd /app

# Copy validator.py from solution directory to /app/validator.py
# In Harbor, the solution directory is mounted at /solution/
cp /solution/validator.py /app/validator.py

# Make validator.py executable
chmod +x /app/validator.py

# Run the validator
python /app/validator.py

# Verify outputs were created
if [ ! -f /app/output/valid_chain.jsonl ]; then
    echo "Error: valid_chain.jsonl not created"
    exit 1
fi

if [ ! -f /app/output/validation_report.json ]; then
    echo "Error: validation_report.json not created"
    exit 1
fi

# Verify JSON format
python -c "import json; json.load(open('/app/output/validation_report.json'))"

echo "Solution completed successfully"


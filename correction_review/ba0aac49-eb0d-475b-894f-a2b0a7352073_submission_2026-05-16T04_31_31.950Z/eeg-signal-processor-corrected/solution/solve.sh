#!/bin/bash
# CANARY_STRING_PLACEHOLDER
set -e

cd /app

# Default CSV file path
CSV_FILE="${CSV_FILE:-/workspace/eeg_data.csv}"

# Parse CLI arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --bands) BANDS="$2"; shift 2 ;;
        --output-dir) OUTPUT_DIR="$2"; shift 2 ;;
        --fs) FS="$2"; shift 2 ;;
        *) CSV_FILE="$1"; shift ;;
    esac
done

# Run the Python solution
python3 /solution/solution.py "$CSV_FILE" ${BANDS:+--bands $BANDS} ${OUTPUT_DIR:+--output-dir "$OUTPUT_DIR"} ${FS:+--fs $FS}

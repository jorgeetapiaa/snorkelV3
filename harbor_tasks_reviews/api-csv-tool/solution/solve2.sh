#!/bin/bash
# Oracle solution for milestone 2: Implement Data Transformation to CSV.
set -e

mkdir -p /app/output

# Export logs to CSV via API
curl -s http://127.0.0.1:3000/api/logs/csv > /app/output/logs.csv

# Verify CSV was created with content
if [ ! -s /app/output/logs.csv ]; then
  echo "Error: CSV file is empty or missing"
  exit 1
fi

# Verify headers
head -1 /app/output/logs.csv | grep -q "id,timestamp,level,source,message" || {
  echo "Error: CSV headers incorrect"
  exit 1
}

echo "Milestone 2 complete: CSV exported to /app/output/logs.csv"

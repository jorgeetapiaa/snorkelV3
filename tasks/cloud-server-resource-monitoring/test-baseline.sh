#!/bin/bash
cp /task/solution.sh /app/
cd /app
bash solution.sh
echo "=== srv-04 baseline stats ==="
python3 -c "
import json
with open('/app/output/anomaly_report.json') as f:
    data = json.load(f)
    baseline = data['baseline_stats']['srv-04']
    print(f\"total_readings: {baseline['total_readings']} (type: {type(baseline['total_readings']).__name__})\")
    print(f\"unique_metrics: {baseline['unique_metrics']} (type: {type(baseline['unique_metrics']).__name__})\")
    print(f\"avg_value: {baseline['avg_value']} (type: {type(baseline['avg_value']).__name__})\")
    print(f\"stddev_value: {baseline['stddev_value']} (type: {type(baseline['stddev_value']).__name__})\")
    print(f\"reading_rate_per_minute: {baseline['reading_rate_per_minute']} (type: {type(baseline['reading_rate_per_minute']).__name__})\")
    
    # Check decimal places
    for key in ['avg_value', 'stddev_value', 'reading_rate_per_minute']:
        val = baseline[key]
        dec_str = str(val).split('.')[-1] if '.' in str(val) else '0'
        print(f\"{key} decimal places: {len(dec_str)}\")
"

echo ""
echo "=== Raw JSON check ==="
grep '"srv-04"' /app/output/anomaly_report.json -A 7

#!/bin/bash
# Oracle solution for milestone 3: Automate Visualization with Superset.
# Creates superset_automate.py from scratch, then runs it.
set -e

mkdir -p /app/output /app/scripts

# Create superset_automate.py
cat > /app/scripts/superset_automate.py << 'PY'
#!/usr/bin/env python3
import csv, json, sqlite3, os
os.makedirs('/app/output', exist_ok=True)

# M3 depends on M2 output: read CSV input explicitly.
with open('/app/output/logs.csv', newline='') as fh:
    reader = csv.reader(fh)
    next(reader, None)

conn = sqlite3.connect('/app/data/logs.db')
cur = conn.cursor()
cur.execute('SELECT 1 FROM logs LIMIT 1')
if not cur.fetchone():
    conn.close()
    raise SystemExit('No log data')
cur.execute('PRAGMA table_info(logs)')
pragma_rows = cur.fetchall()
conn.close()
columns = [{'column_name': r[1], 'type': r[2] or ''} for r in pragma_rows]
dataset = {
    'table_name': 'logs', 'schema': 'main',
    'columns': columns,
    'database_uri': 'sqlite:////app/data/logs.db', 'description': 'Log ingestion dataset'
}

with open('/app/output/logs_dataset.json', 'w') as f:
    json.dump(dataset, f, indent=2)
with open('/app/output/superset_done.txt', 'w') as f:
    f.write('ok')
print('Wrote logs_dataset.json and superset_done.txt')
PY

python3 /app/scripts/superset_automate.py

[ -f /app/output/logs_dataset.json ] || { echo "Error: logs_dataset.json not created"; exit 1; }
[ -f /app/output/superset_done.txt ] || { echo "Error: superset_done.txt not created"; exit 1; }
[ "$(cat /app/output/superset_done.txt)" = "ok" ] || { echo "Error: superset_done.txt content incorrect"; exit 1; }

echo "Milestone 3 complete: Superset automation finished"

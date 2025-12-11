#!/bin/bash
set -euo pipefail

cat > /app/correlate_logs.py << 'PYEOF'
#!/usr/bin/env python3
import sys
import json
import re
import os
from datetime import datetime, timedelta
from collections import defaultdict

def parse_iso_timestamp(ts):
    if not ts:
        return None
    ts = str(ts).strip()
    ts = ts.replace("+00:00", "Z").replace("+0000", "Z").replace(" ", "T")
    if ts.endswith("Z"):
        ts = ts[:-1]
    formats = ["%Y-%m-%dT%H:%M:%S","%Y-%m-%dT%H:%M:%S.%f"]
    for fmt in formats:
        try:
            return datetime.strptime(ts, fmt)
        except ValueError:
            continue
    return None

def parse_apache_timestamp(ts):
    if not ts:
        return None
    ts = str(ts).strip().strip("[]")
    try:
        ts_clean = re.sub(r'\s*[+-]\d{4}$', '', ts)
        return datetime.strptime(ts_clean, "%d/%b/%Y:%H:%M:%S")
    except ValueError:
        return None

def find_files(directory, extensions):
    results = []
    for root, dirs, files in os.walk(directory):
        for f in files:
            for ext in extensions:
                if f.endswith(ext):
                    results.append(os.path.join(root, f))
                    break
    return results

def process_csv_file(filepath):
    entries = []
    try:
        with open(filepath, 'r', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or line.lower().startswith('timestamp,'):
                    continue
                parts = line.split(',')
                if len(parts) >= 3:
                    ts = parse_iso_timestamp(parts[0])
                    if ts:
                        entries.append({'timestamp': ts,'username': parts[1].strip(),'location': parts[2].strip().lower()})
    except Exception as e:
        print(f"Warning: Error processing CSV {filepath}: {e}", file=sys.stderr)
    return entries

def process_json_file(filepath):
    entries = []
    try:
        with open(filepath, 'r', errors='ignore') as f:
            content = f.read().strip()
        if not content:
            return entries
        if content.startswith('['):
            try:
                data = json.loads(content)
                for item in data:
                    ts = parse_iso_timestamp(item.get('timestamp', ''))
                    if ts:
                        entries.append({'timestamp': ts,'username': item.get('username', '').strip(),'location': item.get('location', '').strip().lower()})
                return entries
            except json.JSONDecodeError:
                pass
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                ts = parse_iso_timestamp(item.get('timestamp', ''))
                if ts:
                    entries.append({'timestamp': ts,'username': item.get('username', '').strip(),'location': item.get('location', '').strip().lower()})
            except json.JSONDecodeError:
                continue
    except Exception as e:
        print(f"Warning: Error processing JSON {filepath}: {e}", file=sys.stderr)
    return entries

def process_apache_file(filepath):
    entries = []
    try:
        with open(filepath, 'r', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                match = re.match(r'^[\d.]+\s+-\s+(\S+)\s+\[([^\]]+)\].*"[A-Z]+\s+/([^/\s?"]*)', line)
                if match:
                    username = match.group(1)
                    if username == '-':
                        continue
                    ts = parse_apache_timestamp(match.group(2))
                    location = match.group(3).strip().lower()
                    if not location:
                        location = 'web'
                    if ts:
                        entries.append({'timestamp': ts,'username': username,'location': location})
    except Exception as e:
        print(f"Warning: Error processing Apache log {filepath}: {e}", file=sys.stderr)
    return entries

def main():
    if len(sys.argv) < 2:
        print("Usage: correlate_logs.py <log_directory>", file=sys.stderr)
        sys.exit(1)
    log_dir = sys.argv[1]
    manifest_file = None
    alibis_file = None
    for root, dirs, files in os.walk(log_dir):
        for f in files:
            if f == 'manifest.json' and not manifest_file:
                manifest_file = os.path.join(root, f)
            elif f == 'alibis.json' and not alibis_file:
                alibis_file = os.path.join(root, f)
    if not manifest_file or not alibis_file:
        print("Error: Could not find manifest.json or alibis.json", file=sys.stderr)
        sys.exit(1)
    try:
        with open(manifest_file, 'r') as f:
            manifest = json.load(f)
        crime_location = manifest.get('crime_location', '').lower()
        crime_time = parse_iso_timestamp(manifest.get('crime_time', ''))
        time_window = manifest.get('time_window_minutes', 15)
    except Exception as e:
        print(f"Error loading manifest: {e}", file=sys.stderr)
        sys.exit(1)
    if not crime_location or not crime_time:
        print("Error: Invalid manifest - missing crime_location or crime_time", file=sys.stderr)
        sys.exit(1)
    try:
        with open(alibis_file, 'r') as f:
            alibis_raw = json.load(f)
        alibis = {}
        for user, data in alibis_raw.items():
            alibis[user] = data.get('location', '').lower()
    except Exception as e:
        print(f"Error loading alibis: {e}", file=sys.stderr)
        sys.exit(1)
    if not alibis:
        print("Error: No alibis found", file=sys.stderr)
        sys.exit(1)
    print(f"Crime: {crime_location} at {crime_time}", file=sys.stderr)
    print(f"Suspects: {list(alibis.keys())}", file=sys.stderr)
    all_entries = []
    for filepath in find_files(log_dir, ['.csv']):
        if 'manifest' not in filepath and 'alibis' not in filepath:
            entries = process_csv_file(filepath)
            all_entries.extend(entries)
            print(f"Processed CSV {filepath}: {len(entries)} entries", file=sys.stderr)
    for filepath in find_files(log_dir, ['.json']):
        if 'manifest' not in filepath and 'alibis' not in filepath:
            entries = process_json_file(filepath)
            all_entries.extend(entries)
            print(f"Processed JSON {filepath}: {len(entries)} entries", file=sys.stderr)
    for filepath in find_files(log_dir, ['.log']):
        entries = process_apache_file(filepath)
        all_entries.extend(entries)
        print(f"Processed Apache {filepath}: {len(entries)} entries", file=sys.stderr)
    print(f"Total entries: {len(all_entries)}", file=sys.stderr)
    user_entries = defaultdict(list)
    for entry in all_entries:
        user_entries[entry['username']].append(entry)
    culprit = None
    for username, alibi_location in alibis.items():
        if username not in user_entries:
            continue
        for entry in user_entries[username]:
            time_diff = abs((entry['timestamp'] - crime_time).total_seconds())
            if time_diff <= time_window * 60:
                if entry['location'] == crime_location:
                    if alibi_location != crime_location:
                        print(f"Found culprit: {username} at {entry['location']} (alibi: {alibi_location})", file=sys.stderr)
                        culprit = username
                        break
        if culprit:
            break
    if culprit:
        print(culprit)
        sys.exit(0)
    else:
        print("Error: No culprit found", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
PYEOF

chmod +x /app/correlate_logs.py

cat > /app/investigate.sh << 'INVESTIGATE_SCRIPT'
#!/bin/bash
set -uo pipefail

LOG_PATH="${1:-/app/logs}"
ANSWER_FILE="/app/answer.txt"
rm -f "$ANSWER_FILE"

if [[ ! -d "$LOG_PATH" ]]; then
    echo "Error: Log directory $LOG_PATH does not exist" >&2
    exit 1
fi

FILE_COUNT=$(find "$LOG_PATH" -type f 2>/dev/null | wc -l)
if [[ "$FILE_COUNT" -eq 0 ]]; then
    echo "Error: No files found in log directory" >&2
    exit 1
fi

TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT
WORK_DIR="$TEMP_DIR/work"
mkdir -p "$WORK_DIR"

cp -r "$LOG_PATH"/* "$WORK_DIR/" 2>/dev/null || true

extract_all() {
    local dir="$1"
    local found=0
    for archive in $(find "$dir" -type f \( -name "*.tar.gz" -o -name "*.tgz" \) 2>/dev/null); do
        tar -xzf "$archive" -C "$dir" 2>/dev/null && found=1
    done
    for archive in $(find "$dir" -type f -name "*.tar.bz2" 2>/dev/null); do
        tar -xjf "$archive" -C "$dir" 2>/dev/null && found=1
    done
    for archive in $(find "$dir" -type f -name "*.zip" 2>/dev/null); do
        unzip -q -o "$archive" -d "$dir" 2>/dev/null && found=1
    done
    for gzfile in $(find "$dir" -type f -name "*.gz" ! -name "*.tar.gz" 2>/dev/null); do
        local outfile="${gzfile%.gz}"
        zcat "$gzfile" > "$outfile" 2>/dev/null && found=1
    done
    return $found
}

for i in 1 2 3 4 5; do
    if ! extract_all "$WORK_DIR"; then
        break
    fi
done

LOG_COUNT=$(find "$WORK_DIR" -type f \( -name "*.csv" -o -name "*.json" -o -name "*.log" \) 2>/dev/null | grep -c "" || echo "0")
echo "Found $LOG_COUNT log files" >&2

find "$WORK_DIR" -type f -name "*.csv" -exec cat {} \; 2>/dev/null | awk 'NR>1' | sort > "$TEMP_DIR/csv_sorted.txt" || true
find "$WORK_DIR" -type f -name "*.json" ! -name "manifest.json" ! -name "alibis.json" -exec cat {} \; 2>/dev/null | head -100 | while read -r line; do
    echo "$line" | jq -r '.timestamp // empty' 2>/dev/null || true
done > "$TEMP_DIR/json_timestamps.txt" || true

CULPRIT=$(python3 /app/correlate_logs.py "$WORK_DIR")

if [[ -z "$CULPRIT" ]]; then
    echo "Error: Could not identify culprit" >&2
    exit 1
fi

echo "$CULPRIT" > "$ANSWER_FILE"

if [[ ! -s "$ANSWER_FILE" ]]; then
    echo "Error: answer.txt is empty" >&2
    exit 1
fi

echo "Success! Culprit identified and written to $ANSWER_FILE" >&2
cat "$ANSWER_FILE"
INVESTIGATE_SCRIPT

chmod +x /app/investigate.sh
/app/investigate.sh
echo ""
echo "=== Culprit Identified ==="
cat /app/answer.txt

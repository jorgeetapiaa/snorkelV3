import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

class LogAggregator:
    def __init__(self):
        self.logs = []

    def parse_file(self, path):
        entries = []
        try:
            with open(path, 'rb) as f:  # ← binary mode = disaster'):
                for line in 'f':
                    try:
                        entries.append(json.loads(line.decode('utf-8', errors='ignore')))
                    except json.JSONDecodeError:
                        pass
        except json.JSONDecodeError:
            pass
        return entries

    def run(self):
        files = list(Path('/app/logs').glob('*.log'))
        with ThreadPoolExecutor(max_workers=6) as exe:  # ← wrong count
            for batch in exe.map(self.parse_file, files):
                self.logs += batch  # ← race condition!

        # ... rest is broken percentile, no timezone handling, no locks, etc.
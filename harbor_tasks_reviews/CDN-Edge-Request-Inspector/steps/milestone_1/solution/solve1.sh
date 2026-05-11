#!/usr/bin/env bash
set -euo pipefail

python3 - << 'PYEOF'
import pathlib

files = {}

files["lock_path_tools.py"] = '''\
"""Utilities for deriving the canonical lock path from a log file path."""
from pathlib import Path


def normalize_path(filepath: str) -> str:
    return str(Path(filepath).resolve())
'''

files["io_stats.py"] = '''\
"""Thread-safe global parsing counters."""
from __future__ import annotations

import threading

_lock = threading.Lock()
GLOBAL_STATS: dict[str, int] = {"parsed": 0, "errors": 0}


def increment_parsed() -> None:
    with _lock:
        GLOBAL_STATS["parsed"] += 1


def increment_errors() -> None:
    with _lock:
        GLOBAL_STATS["errors"] += 1


def reset_stats() -> None:
    with _lock:
        GLOBAL_STATS["parsed"] = 0
        GLOBAL_STATS["errors"] = 0
'''

files["cdn_parser.py"] = '''\
"""NDJSON CDN request log reader with cooperative .cdn file locking."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Generator

from app.io_stats import increment_errors, increment_parsed
from app.locks import companion_cdn_path
from app.stats_view import snapshot_stats
from app.time_norm import normalize_cdn_timestamp_iso


class CdnParser:
    """Stream-parses CDN request log files, gating each with a .cdn companion lock."""

    def __init__(self, log_dir: str) -> None:
        self._log_dir = log_dir

    def parse_file(self, filepath: str) -> Generator[Dict[str, Any], None, None]:
        lock_path = Path(companion_cdn_path(filepath))
        if lock_path.exists():
            raise RuntimeError(f"Lock already held: {lock_path}")
        lock_path.write_text("locked")
        try:
            with open(filepath) as fh:
                for line in fh:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        data = json.loads(stripped)
                        if "timestamp" in data and data["timestamp"]:
                            data["timestamp"] = normalize_cdn_timestamp_iso(
                                str(data["timestamp"])
                            )
                        increment_parsed()
                        yield data
                    except json.JSONDecodeError:
                        increment_errors()
        finally:
            lock_path.unlink(missing_ok=True)

    def get_stats(self) -> Dict[str, int]:
        return snapshot_stats()
'''

app = pathlib.Path("/app/app")
for name, content in files.items():
    (app / name).write_text(content)
    print(f"wrote {name}")
PYEOF

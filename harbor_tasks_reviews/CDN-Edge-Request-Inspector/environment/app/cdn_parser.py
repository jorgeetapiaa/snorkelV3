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
        # BUG: no try/finally — lock not released if open() raises or exception mid-parse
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
        lock_path.unlink(missing_ok=True)

    def get_stats(self) -> Dict[str, int]:
        return snapshot_stats()

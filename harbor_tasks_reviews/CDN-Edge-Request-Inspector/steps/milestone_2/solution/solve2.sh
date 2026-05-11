#!/usr/bin/env bash
set -euo pipefail

python3 - << 'PYEOF'
import pathlib

files = {}

files["time_norm.py"] = '''\
"""Timestamp normalization for CDN request log records."""
from __future__ import annotations

from datetime import datetime, timezone


def normalize_cdn_timestamp_iso(raw: str) -> str:
    if not raw or not raw.strip():
        return ""
    raw = raw.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    if dt.microsecond:
        return dt.isoformat()
    return dt.replace(microsecond=0).isoformat()
'''

files["origin_norm.py"] = '''\
"""Field anchoring for missing or blank origin identifiers."""
from __future__ import annotations

from typing import Optional


def should_anchor_unknown_origin(origin_id: Optional[str]) -> bool:
    return not origin_id or not origin_id.strip()
'''

files["cache_check.py"] = '''\
"""Cache status classification for CDN request records."""


def is_miss(cache_status: str) -> bool:
    return cache_status == "MISS"
'''

app = pathlib.Path("/app/app")
for name, content in files.items():
    (app / name).write_text(content)
    print(f"wrote {name}")
PYEOF

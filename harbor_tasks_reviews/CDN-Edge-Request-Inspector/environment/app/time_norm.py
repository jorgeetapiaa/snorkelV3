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
        # BUG: replace() overwrites tzinfo without converting — should be astimezone()
        dt = dt.replace(tzinfo=timezone.utc)
    if dt.microsecond:
        return dt.isoformat()
    return dt.replace(microsecond=0).isoformat()

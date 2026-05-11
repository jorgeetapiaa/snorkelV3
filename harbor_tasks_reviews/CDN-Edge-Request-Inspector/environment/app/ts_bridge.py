"""Parse a normalized ISO timestamp string back to a UTC datetime."""
from __future__ import annotations

from datetime import datetime, timezone


def cdn_datetime_from_iso(ts_str: str) -> datetime:
    if not ts_str:
        return datetime.fromtimestamp(0, tz=timezone.utc)
    dt = datetime.fromisoformat(ts_str)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

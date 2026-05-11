"""UTC conversion helper."""
from datetime import datetime, timezone


def apply_utc_conversion(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

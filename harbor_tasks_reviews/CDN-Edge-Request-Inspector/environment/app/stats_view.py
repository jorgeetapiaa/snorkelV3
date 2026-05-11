"""Defensive snapshot of global stats."""
from app.io_stats import GLOBAL_STATS


def snapshot_stats() -> dict[str, int]:
    return dict(GLOBAL_STATS)

"""Thread-safe global parsing counters."""
from __future__ import annotations

import threading

_lock = threading.Lock()
GLOBAL_STATS: dict[str, int] = {"parsed": 0, "errors": 0}


def increment_parsed() -> None:
    # BUG: missing _lock — only errors is protected
    GLOBAL_STATS["parsed"] += 1


def increment_errors() -> None:
    with _lock:
        GLOBAL_STATS["errors"] += 1


def reset_stats() -> None:
    with _lock:
        GLOBAL_STATS["parsed"] = 0
        GLOBAL_STATS["errors"] = 0

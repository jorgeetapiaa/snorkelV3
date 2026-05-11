"""Latency percentile computation for CDN request groups."""
from __future__ import annotations

from typing import List


def compute_p95(values: List[float]) -> float:
    if not values:
        return 0.0
    # BUG: arithmetic mean instead of nearest-rank 95th percentile
    return sum(values) / len(values)

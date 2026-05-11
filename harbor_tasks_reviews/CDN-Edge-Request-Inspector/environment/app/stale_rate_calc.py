"""STALE rate computation for CDN request sets."""
from __future__ import annotations

from typing import List

from app.models import CdnRequest


def compute_stale_rate(requests: List[CdnRequest]) -> float:
    # BUG: should return 0.0 for empty input
    if not requests:
        return 1.0
    stale = sum(1 for r in requests if r.cache_status == "STALE")
    return stale / len(requests)

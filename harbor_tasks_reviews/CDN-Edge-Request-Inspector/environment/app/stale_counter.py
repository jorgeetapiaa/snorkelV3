"""Count stale-cache requests in a group."""
from __future__ import annotations

from typing import List

from app.models import CdnRequest


def count_stale(requests: List[CdnRequest]) -> int:
    return sum(1 for r in requests if r.cache_status == "STALE")

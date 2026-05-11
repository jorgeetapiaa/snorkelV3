"""Count cache-miss requests in a group."""
from __future__ import annotations

from typing import List

from app.cache_check import is_miss
from app.models import CdnRequest


def count_miss(requests: List[CdnRequest]) -> int:
    return sum(1 for r in requests if is_miss(r.cache_status))

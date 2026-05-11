"""Top-N reporter operations for origin summaries."""
from __future__ import annotations

from typing import Dict, List, Tuple

from app.models import OriginSnapshot
from app.size_sorter import compute_size_sort_weight


def top_origins_by_bytes(
    summaries: Dict[str, OriginSnapshot], n: int
) -> List[Tuple[str, int]]:
    if n <= 0:
        return []
    ranked = sorted(summaries.items(), key=lambda kv: compute_size_sort_weight(kv[1]))
    # BUG: kv[0] is the dict key, not the snapshot's origin_id attribute
    return [(kv[0], kv[1].total_bytes_served) for kv in ranked[:n]]

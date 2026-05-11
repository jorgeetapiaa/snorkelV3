"""Sort key for descending total_bytes_served with lexicographic tie-break."""
from __future__ import annotations

from typing import Tuple

from app.models import OriginSnapshot


def compute_size_sort_weight(snapshot: OriginSnapshot) -> Tuple[int, str]:
    return (-snapshot.total_bytes_served, snapshot.origin_id)

#!/usr/bin/env bash
set -euo pipefail

python3 - << 'PYEOF'
import pathlib

files = {}

files["cursor_math.py"] = '''\
"""Cursor arithmetic for paginated event queries."""
from __future__ import annotations

from typing import Optional


def next_page_cursor(page_token: int, page_size: int, total_rows: int) -> Optional[int]:
    next_pos = page_token + page_size
    if next_pos < total_rows:
        return next_pos
    return None
'''

files["reporter_ops.py"] = '''\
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
    return [(kv[1].origin_id, kv[1].total_bytes_served) for kv in ranked[:n]]
'''

files["stale_rate_calc.py"] = '''\
"""STALE rate computation for CDN request sets."""
from __future__ import annotations

from typing import List

from app.models import CdnRequest


def compute_stale_rate(requests: List[CdnRequest]) -> float:
    if not requests:
        return 0.0
    stale = sum(1 for r in requests if r.cache_status == "STALE")
    return stale / len(requests)
'''

app = pathlib.Path("/app/app")
for name, content in files.items():
    (app / name).write_text(content)
    print(f"wrote {name}")
PYEOF

#!/usr/bin/env bash
set -euo pipefail

python3 - << 'PYEOF'
import pathlib

files = {}

files["p95_calc.py"] = '''\
"""Latency percentile computation for CDN request groups."""
from __future__ import annotations

import math
from typing import List


def compute_p95(values: List[float]) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = math.ceil(0.95 * len(sorted_vals)) - 1
    return sorted_vals[idx]
'''

files["models.py"] = '''\
"""Domain models for CDN request log ingestion."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class CdnRequest:
    ts: datetime
    request_id: str
    edge_node_id: str
    origin_id: str
    path: str
    cache_status: str
    status_code: int
    ttfb_ms: float
    bytes_served: int


@dataclass
class OriginSnapshot:
    origin_id: str
    anchor_request_id: str
    request_count: int
    miss_count: int
    stale_count: int
    total_bytes_served: int
    first_ts: datetime
    last_ts: datetime
    p95_ttfb_ms: float
    miss_rate: float

    @property
    def span_seconds(self) -> float:
        return (self.last_ts - self.first_ts).total_seconds()
'''

files["anchor_selector.py"] = '''\
"""Select the earliest-submitted request for anchor attribution."""
from __future__ import annotations

from typing import List

from app.models import CdnRequest


def select_first_request(requests: List[CdnRequest]) -> CdnRequest:
    return min(requests, key=lambda r: r.ts)
'''

app = pathlib.Path("/app/app")
for name, content in files.items():
    (app / name).write_text(content)
    print(f"wrote {name}")
PYEOF

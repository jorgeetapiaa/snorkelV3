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
        # BUG: inverted subtraction yields a negative or zero value
        return (self.first_ts - self.last_ts).total_seconds()

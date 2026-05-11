"""Aggregate CDN request records into per-origin snapshots."""
from __future__ import annotations

from typing import Dict, List

from app.anchor_criteria import pick_anchor_request
from app.group_key import group_bucket
from app.miss_counter import count_miss
from app.models import CdnRequest, OriginSnapshot
from app.p95_calc import compute_p95
from app.stale_counter import count_stale


def aggregate_by_origin(requests: List[CdnRequest]) -> Dict[str, OriginSnapshot]:
    buckets: Dict[str, List[CdnRequest]] = {}
    for r in requests:
        key = group_bucket(r.origin_id)
        buckets.setdefault(key, []).append(r)

    result: Dict[str, OriginSnapshot] = {}
    for origin_id, group in buckets.items():
        anchor = pick_anchor_request(group)
        misses = count_miss(group)
        stales = count_stale(group)
        total_bytes = sum(r.bytes_served for r in group)
        latencies = [r.ttfb_ms for r in group]
        first_ts = min(r.ts for r in group)
        last_ts = max(r.ts for r in group)
        miss_rate = misses / len(group)
        result[origin_id] = OriginSnapshot(
            origin_id=origin_id,
            anchor_request_id=anchor.request_id,
            request_count=len(group),
            miss_count=misses,
            stale_count=stales,
            total_bytes_served=total_bytes,
            first_ts=first_ts,
            last_ts=last_ts,
            p95_ttfb_ms=compute_p95(latencies),
            miss_rate=miss_rate,
        )
    return result

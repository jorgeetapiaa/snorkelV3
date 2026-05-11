"""Convert raw NDJSON dicts to typed CdnRequest objects."""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from app.models import CdnRequest
from app.origin_norm import should_anchor_unknown_origin
from app.ts_bridge import cdn_datetime_from_iso


def materialize_requests(rows: Iterable[Dict[str, Any]]) -> List[CdnRequest]:
    result: List[CdnRequest] = []
    for row in rows:
        ts_raw = row.get("timestamp", "")
        ts = cdn_datetime_from_iso(str(ts_raw) if ts_raw else "")
        origin_raw: Optional[str] = row.get("origin_id") if "origin_id" in row else None
        origin_id = "unknown-origin" if should_anchor_unknown_origin(origin_raw) else str(origin_raw)
        result.append(CdnRequest(
            ts=ts,
            request_id=str(row.get("request_id", "")),
            edge_node_id=str(row.get("edge_node_id", "")),
            origin_id=origin_id,
            path=str(row.get("path", "/")),
            cache_status=str(row.get("cache_status", "UNKNOWN")),
            status_code=int(row.get("status_code", 0)),
            ttfb_ms=float(row.get("ttfb_ms", 0.0)),
            bytes_served=int(row.get("bytes_served", 0)),
        ))
    return result

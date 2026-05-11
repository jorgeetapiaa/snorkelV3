"""Public entry points for the CDN request log ingestion service."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from app.cdn_parser import CdnParser
from app.io_stats import GLOBAL_STATS, reset_stats
from app.models import CdnRequest, OriginSnapshot

_GLOBAL_STATS = GLOBAL_STATS


class Aggregator:
    """High-level CDN request analytics entrypoints."""

    def __init__(self, parser: CdnParser) -> None:
        self._parser = parser

    def query_events(
        self, filepath: str, limit: int = 100, page_token: int = 0
    ) -> Tuple[List[Dict[str, Any]], Optional[int]]:
        if limit <= 0:
            raise ValueError(f"limit must be positive, got {limit}")
        if page_token < 0:
            raise ValueError(f"page_token must be non-negative, got {page_token}")
        from app.cursor_math import next_page_cursor
        rows = list(self._parser.parse_file(filepath))
        if page_token >= len(rows):
            return [], None
        chunk = rows[page_token : page_token + limit]
        if len(chunk) < limit:
            return chunk, None
        return chunk, next_page_cursor(page_token, len(chunk), len(rows))

    def by_origin(self, requests: List[CdnRequest]) -> Dict[str, OriginSnapshot]:
        from app.aggregator import aggregate_by_origin
        return aggregate_by_origin(requests)

    def in_window(
        self, requests: List[CdnRequest], start: datetime, end: datetime
    ) -> List[CdnRequest]:
        from app.windows import filter_in_window
        return filter_in_window(requests, start, end)

    def stale_rate(self, requests: List[CdnRequest]) -> float:
        from app.stale_rate_calc import compute_stale_rate
        return compute_stale_rate(requests)

    def materialize(self, filepath: str) -> List[CdnRequest]:
        from app.ingest import materialize_requests
        return materialize_requests(self._parser.parse_file(filepath))


class Reporter:
    """Origin-level rollups derived from snapshots."""

    def top_origins(
        self, summaries: Dict[str, OriginSnapshot], n: int
    ) -> List[Tuple[str, int]]:
        from app.reporter_ops import top_origins_by_bytes
        return top_origins_by_bytes(summaries, n)


__all__ = ["CdnParser", "Aggregator", "Reporter", "_GLOBAL_STATS", "reset_stats"]

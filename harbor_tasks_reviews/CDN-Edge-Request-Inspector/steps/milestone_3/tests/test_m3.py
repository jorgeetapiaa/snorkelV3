"""Milestone 3: Origin rollups, p95 TTFB, cache miss counting, anchor attribution."""

from __future__ import annotations

import random
from datetime import datetime, timezone

import pytest

from app.aggregator import aggregate_by_origin
from app.models import CdnRequest


class TestMilestone3:
    """Origin aggregations produce correct counts, rates, and anchor attribution."""

    def _req(
        self,
        origin_id: str,
        request_id: str,
        ts: str,
        cache_status: str = "HIT",
        ttfb_ms: float = 20.0,
        bytes_served: int = 1024,
    ) -> CdnRequest:
        parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return CdnRequest(
            ts=parsed,
            request_id=request_id,
            edge_node_id="edge-1",
            origin_id=origin_id,
            path="/index.js",
            cache_status=cache_status,
            status_code=200,
            ttfb_ms=ttfb_ms,
            bytes_served=bytes_served,
        )

    def test_groups_by_origin(self) -> None:
        """Requests with different origin_id values must land in separate snapshots."""
        reqs = [
            self._req("origin-api", "r1", "2024-01-01T00:00:00Z"),
            self._req("origin-static", "r2", "2024-01-01T00:01:00Z"),
        ]
        summaries = aggregate_by_origin(reqs)
        assert len(summaries) == 2
        assert "origin-api" in summaries
        assert "origin-static" in summaries

    def test_grouping_is_case_sensitive(self) -> None:
        """Origin IDs differing only by case must remain separate buckets."""
        reqs = [
            self._req("ORIGIN-API", "r1", "2024-01-01T00:00:00Z"),
            self._req("origin-api", "r2", "2024-01-01T00:01:00Z"),
        ]
        summaries = aggregate_by_origin(reqs)
        assert len(summaries) == 2

    def test_request_count(self) -> None:
        """request_count must equal the number of requests for that origin."""
        reqs = [
            self._req("origin-api", f"r{i}", f"2024-01-01T{i:02d}:00:00Z")
            for i in range(3)
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.request_count == 3

    def test_miss_count_counts_miss_only(self) -> None:
        """miss_count must count only MISS requests — STALE and BYPASS must not be included."""
        reqs = [
            self._req("origin-api", "r1", "2024-01-01T00:00:00Z", cache_status="MISS"),
            self._req("origin-api", "r2", "2024-01-01T01:00:00Z", cache_status="STALE"),
            self._req("origin-api", "r3", "2024-01-01T02:00:00Z", cache_status="BYPASS"),
            self._req("origin-api", "r4", "2024-01-01T03:00:00Z", cache_status="HIT"),
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.miss_count == 1

    def test_stale_count_counts_stale_only(self) -> None:
        """stale_count must count only STALE requests."""
        reqs = [
            self._req("origin-api", "r1", "2024-01-01T00:00:00Z", cache_status="STALE"),
            self._req("origin-api", "r2", "2024-01-01T01:00:00Z", cache_status="STALE"),
            self._req("origin-api", "r3", "2024-01-01T02:00:00Z", cache_status="MISS"),
            self._req("origin-api", "r4", "2024-01-01T03:00:00Z", cache_status="HIT"),
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.stale_count == 2

    def test_total_bytes_served(self) -> None:
        """total_bytes_served must be the sum of bytes_served across all requests."""
        reqs = [
            self._req("origin-api", "r1", "2024-01-01T00:00:00Z", bytes_served=1000),
            self._req("origin-api", "r2", "2024-01-01T01:00:00Z", bytes_served=2000),
            self._req("origin-api", "r3", "2024-01-01T02:00:00Z", bytes_served=500),
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.total_bytes_served == 3500

    def test_miss_rate(self) -> None:
        """miss_rate must equal miss_count divided by request_count."""
        reqs = [
            self._req("origin-api", "r1", "2024-01-01T00:00:00Z", cache_status="MISS"),
            self._req("origin-api", "r2", "2024-01-01T01:00:00Z", cache_status="HIT"),
            self._req("origin-api", "r3", "2024-01-01T02:00:00Z", cache_status="HIT"),
            self._req("origin-api", "r4", "2024-01-01T03:00:00Z", cache_status="HIT"),
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.miss_rate == pytest.approx(0.25)

    def test_p95_ttfb_ms_nearest_rank(self) -> None:
        """p95_ttfb_ms must use nearest-rank method, not arithmetic mean."""
        reqs = [
            self._req("origin-api", "r", f"2024-01-01T{i // 60:02d}:{i % 60:02d}:00Z",
                      ttfb_ms=float((i + 1) * 10))
            for i in range(100)
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.p95_ttfb_ms == pytest.approx(950.0)

    def test_p95_small_n_uses_nearest_rank(self) -> None:
        """Nearest-rank p95 on 10 values returns the 10th element, not the 9th."""
        reqs = [
            self._req("origin-api", "r", f"2024-01-01T00:{i:02d}:00Z",
                      ttfb_ms=float((i + 1) * 10))
            for i in range(10)
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.p95_ttfb_ms == pytest.approx(100.0)

    def test_span_seconds_positive(self) -> None:
        """span_seconds must be positive when first and last timestamps differ."""
        reqs = [
            self._req("origin-api", "r1", "2024-01-01T00:00:00Z"),
            self._req("origin-api", "r2", "2024-01-01T01:00:00Z"),
            self._req("origin-api", "r3", "2024-01-01T03:00:00Z"),
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.span_seconds == pytest.approx(10800.0)

    def test_span_seconds_single_request_is_zero(self) -> None:
        """A lone request spans zero seconds."""
        reqs = [self._req("origin-api", "r1", "2024-01-01T00:00:00Z")]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.span_seconds == pytest.approx(0.0)

    def test_anchor_request_id_is_earliest(self) -> None:
        """anchor_request_id must match the request at the earliest timestamp."""
        reqs = [
            self._req("origin-api", "r-late", "2024-01-01T03:00:00Z"),
            self._req("origin-api", "r-early", "2024-01-01T01:00:00Z"),
            self._req("origin-api", "r-mid", "2024-01-01T02:00:00Z"),
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.anchor_request_id == "r-early"

    def test_anchor_tiebreak_uses_file_order(self) -> None:
        """Tied timestamps must keep file-order — the first request in the list wins."""
        ts = "2024-01-01T00:00:00Z"
        r1 = self._req("origin-api", "r-zzz", ts)
        r2 = self._req("origin-api", "r-aaa", ts)
        s = aggregate_by_origin([r1, r2])["origin-api"]
        assert s.anchor_request_id == "r-zzz"

    def test_first_and_last_ts_values(self) -> None:
        """first_ts and last_ts must be the minimum and maximum timestamps in the group."""
        reqs = [
            self._req("origin-api", "r1", "2024-01-01T00:00:00Z"),
            self._req("origin-api", "r2", "2024-01-01T01:00:00Z"),
            self._req("origin-api", "r3", "2024-01-01T03:00:00Z"),
        ]
        s = aggregate_by_origin(reqs)["origin-api"]
        assert s.first_ts == datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)
        assert s.last_ts == datetime(2024, 1, 1, 3, 0, tzinfo=timezone.utc)

    def test_multiple_origins_stay_isolated(self) -> None:
        """Distinct origin names never merge counters."""
        reqs = [
            self._req("origin-a", "r1", "2024-01-01T00:00:00Z", cache_status="MISS"),
            self._req("origin-b", "r2", "2024-01-01T00:01:00Z", cache_status="HIT"),
        ]
        summaries = aggregate_by_origin(reqs)
        assert summaries["origin-a"].miss_count == 1
        assert summaries["origin-b"].miss_count == 0

    def test_dynamic_depth_produces_correct_count(self) -> None:
        """Randomized request depths still yield coherent origin totals."""
        rng = random.Random(42)
        depth = rng.randint(3, 12)
        origin = f"origin-{rng.randint(100, 999)}"
        reqs = [
            self._req(origin, f"r{i}", f"2024-01-01T{i:02d}:00:00Z")
            for i in range(depth)
        ]
        s = aggregate_by_origin(reqs)[origin]
        assert s.request_count == depth

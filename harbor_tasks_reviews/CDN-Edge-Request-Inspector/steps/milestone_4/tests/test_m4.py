"""Milestone 4: Windowing, stale rates, origin bandwidth leaderboard, cursor pagination."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.models import CdnRequest, OriginSnapshot
from app.parser import Aggregator, CdnParser, Reporter


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _req(
    ts_str: str,
    origin_id: str,
    cache_status: str = "HIT",
    bytes_served: int = 1024,
) -> CdnRequest:
    return CdnRequest(
        ts=_ts(ts_str),
        request_id="r1",
        edge_node_id="edge-1",
        origin_id=origin_id,
        path="/index.js",
        cache_status=cache_status,
        status_code=200,
        ttfb_ms=20.0,
        bytes_served=bytes_served,
    )


def _snap(origin_id: str, total_bytes: int, anchor: str = "r1") -> OriginSnapshot:
    epoch = datetime.fromtimestamp(0, tz=timezone.utc)
    return OriginSnapshot(
        origin_id=origin_id,
        anchor_request_id=anchor,
        request_count=1,
        miss_count=0,
        stale_count=0,
        first_ts=epoch,
        last_ts=epoch,
        p95_ttfb_ms=20.0,
        miss_rate=0.0,
        total_bytes_served=total_bytes,
    )


class TestMilestone4:
    """Reporting contracts for slices, ratios, leaderboards, and pagination."""

    def test_in_window_includes_lower_bound(self) -> None:
        """Requests exactly at the window start must remain visible."""
        start = _ts("2024-01-01T00:00:00Z")
        end = _ts("2024-01-02T00:00:00Z")
        reqs = [_req("2024-01-01T00:00:00Z", "o"), _req("2023-12-31T23:59:59Z", "o")]
        agg = Aggregator(CdnParser("/tmp"))
        filtered = agg.in_window(reqs, start, end)
        assert len(filtered) == 1
        assert filtered[0].ts == start

    def test_in_window_includes_upper_bound(self) -> None:
        """Requests exactly at the window end must remain visible."""
        start = _ts("2024-01-01T00:00:00Z")
        end = _ts("2024-01-01T12:00:00Z")
        reqs = [_req("2024-01-01T12:00:00Z", "o"), _req("2024-01-01T12:00:01Z", "o")]
        agg = Aggregator(CdnParser("/tmp"))
        filtered = agg.in_window(reqs, start, end)
        assert len(filtered) == 1
        assert filtered[0].ts == end

    def test_in_window_excludes_outside(self) -> None:
        """Requests strictly outside [start, end] must be excluded."""
        start = _ts("2024-01-01T00:00:00Z")
        end = _ts("2024-01-01T00:00:00Z")
        reqs = [_req("2024-01-01T00:00:00Z", "o"), _req("2024-01-01T00:00:01Z", "o")]
        agg = Aggregator(CdnParser("/tmp"))
        assert len(agg.in_window(reqs, start, end)) == 1

    def test_in_window_empty_returns_empty(self) -> None:
        """An empty request list yields an empty window regardless of bounds."""
        agg = Aggregator(CdnParser("/tmp"))
        result = agg.in_window([], _ts("2024-01-01T00:00:00Z"), _ts("2024-01-02T00:00:00Z"))
        assert result == []

    def test_stale_rate_fraction(self) -> None:
        """stale_rate must equal STALE count divided by total request count."""
        reqs = [
            _req("2024-01-01T00:00:00Z", "o", cache_status="STALE"),
            _req("2024-01-01T01:00:00Z", "o", cache_status="HIT"),
            _req("2024-01-01T02:00:00Z", "o", cache_status="MISS"),
        ]
        agg = Aggregator(CdnParser("/tmp"))
        assert abs(agg.stale_rate(reqs) - (1 / 3)) < 1e-9

    def test_stale_rate_empty_is_zero(self) -> None:
        """stale_rate must return 0.0 for an empty input list."""
        agg = Aggregator(CdnParser("/tmp"))
        assert agg.stale_rate([]) == pytest.approx(0.0)

    def test_stale_rate_no_stale_is_zero(self) -> None:
        """stale_rate must return 0.0 when no requests have STALE status."""
        reqs = [_req("2024-01-01T00:00:00Z", "o", cache_status="HIT")]
        agg = Aggregator(CdnParser("/tmp"))
        assert agg.stale_rate(reqs) == pytest.approx(0.0)

    def test_top_origins_descending_by_bytes(self) -> None:
        """top_origins must rank by descending total_bytes_served."""
        summaries = {
            "a": _snap("origin-a", 100),
            "b": _snap("origin-b", 300),
            "c": _snap("origin-c", 200),
        }
        ranked = Reporter().top_origins(summaries, 3)
        assert [r[0] for r in ranked] == ["origin-b", "origin-c", "origin-a"]
        assert [r[1] for r in ranked] == [300, 200, 100]

    def test_top_origins_n_limits_results(self) -> None:
        """top_origins must return at most n results, selecting the highest-byte origins."""
        summaries = {f"key-{i}": _snap(f"origin-{i}", i * 10) for i in range(1, 6)}
        result = Reporter().top_origins(summaries, 2)
        assert len(result) == 2
        assert result[0][0] == "origin-5"
        assert result[0][1] == 50
        assert result[1][0] == "origin-4"
        assert result[1][1] == 40

    def test_top_origins_zero_returns_empty(self) -> None:
        """top_origins with n=0 must return an empty list."""
        summaries = {"a": _snap("origin-a", 100)}
        assert Reporter().top_origins(summaries, 0) == []

    def test_top_origins_uses_snapshot_origin_id_not_dict_key(self) -> None:
        """Result tuples must use OriginSnapshot.origin_id, not the summaries dict key."""
        summaries = {
            "key-alpha": _snap("origin-actual-a", 50000),
            "key-beta": _snap("origin-actual-b", 10000),
        }
        ranked = Reporter().top_origins(summaries, 2)
        ids = [r[0] for r in ranked]
        assert "origin-actual-a" in ids
        assert "origin-actual-b" in ids
        assert "key-alpha" not in ids
        assert "key-beta" not in ids

    def test_top_origins_lexicographic_tie_break(self) -> None:
        """Equal total_bytes_served must be tie-broken by ascending origin_id."""
        summaries = {
            "x": _snap("origin-zebra", 10000),
            "y": _snap("origin-alpha", 10000),
        }
        ranked = Reporter().top_origins(summaries, 2)
        assert ranked[0][0] == "origin-alpha"
        assert ranked[1][0] == "origin-zebra"

    def test_pagination_token_advances_by_page_size(self, tmp_path: Path) -> None:
        """The next token equals how many rows were skipped plus the page size."""
        log = tmp_path / "page.ndjson"
        line = (
            '{"timestamp":"2024-01-01T00:00:00Z","request_id":"r","edge_node_id":"e",'
            '"origin_id":"origin-api","path":"/f","cache_status":"HIT","status_code":200,'
            '"ttfb_ms":10.0,"bytes_served":512}'
        )
        log.write_text("\n".join([line] * 10))
        agg = Aggregator(CdnParser(str(tmp_path)))
        first, token1 = agg.query_events(str(log), limit=3, page_token=0)
        assert len(first) == 3
        second, token2 = agg.query_events(str(log), limit=3, page_token=token1)
        assert len(second) == 3
        assert token2 == 6

    def test_pagination_returns_none_when_exhausted(self, tmp_path: Path) -> None:
        """Once every record fits in the page, the next token is absent."""
        log = tmp_path / "short.ndjson"
        line = (
            '{"timestamp":"2024-01-01T00:00:00Z","request_id":"r","edge_node_id":"e",'
            '"origin_id":"origin-api","path":"/f","cache_status":"HIT","status_code":200,'
            '"ttfb_ms":10.0,"bytes_served":512}'
        )
        log.write_text("\n".join([line] * 5))
        _, token = Aggregator(CdnParser(str(tmp_path))).query_events(str(log), limit=10, page_token=0)
        assert token is None

    def test_pagination_exact_boundary_returns_none_cursor(self, tmp_path: Path) -> None:
        """A page that ends exactly at EOF must not invent another cursor."""
        log = tmp_path / "exact.ndjson"
        line = (
            '{"timestamp":"2024-01-01T00:00:00Z","request_id":"r","edge_node_id":"e",'
            '"origin_id":"origin-api","path":"/f","cache_status":"HIT","status_code":200,'
            '"ttfb_ms":10.0,"bytes_served":512}'
        )
        log.write_text("\n".join([line] * 10))
        chunk, token = Aggregator(CdnParser(str(tmp_path))).query_events(str(log), limit=10, page_token=0)
        assert len(chunk) == 10
        assert token is None

    def test_pagination_second_page_exact_boundary_returns_none(self, tmp_path: Path) -> None:
        """Final full page on exact boundary ends pagination with None."""
        log = tmp_path / "boundary.ndjson"
        rows_data = [
            '{"timestamp":"2024-01-01T00:00:00Z",'
            f'"request_id":"r{i}","edge_node_id":"e","origin_id":"origin-api",'
            '"path":"/f","cache_status":"HIT","status_code":200,"ttfb_ms":10.0,"bytes_served":512}'
            for i in range(6)
        ]
        log.write_text("\n".join(rows_data))
        agg = Aggregator(CdnParser(str(tmp_path)))
        first, t1 = agg.query_events(str(log), limit=3, page_token=0)
        second, t2 = agg.query_events(str(log), limit=3, page_token=t1)
        assert len(first) == 3 and len(second) == 3
        assert t1 == 3 and t2 is None
        assert isinstance(first[0], dict)
        assert first[0]["request_id"] == "r0"
        assert second[0]["request_id"] == "r3"

    def test_query_events_rejects_negative_page_token(self, tmp_path: Path) -> None:
        """Negative page tokens must raise ValueError."""
        log = tmp_path / "neg.ndjson"
        log.write_text(
            '{"timestamp":"2024-01-01T00:00:00Z","request_id":"r","edge_node_id":"e",'
            '"origin_id":"origin-api","path":"/f","cache_status":"HIT","status_code":200,'
            '"ttfb_ms":10.0,"bytes_served":512}\n'
        )
        with pytest.raises(ValueError):
            Aggregator(CdnParser(str(tmp_path))).query_events(str(log), limit=5, page_token=-1)

    def test_query_events_rejects_zero_limit(self, tmp_path: Path) -> None:
        """Zero limit must raise ValueError."""
        log = tmp_path / "zero.ndjson"
        log.write_text(
            '{"timestamp":"2024-01-01T00:00:00Z","request_id":"r","edge_node_id":"e",'
            '"origin_id":"origin-api","path":"/f","cache_status":"HIT","status_code":200,'
            '"ttfb_ms":10.0,"bytes_served":512}\n'
        )
        with pytest.raises(ValueError):
            Aggregator(CdnParser(str(tmp_path))).query_events(str(log), limit=0, page_token=0)

    def test_query_events_rejects_negative_limit(self, tmp_path: Path) -> None:
        """Negative limit must raise ValueError."""
        log = tmp_path / "neglim.ndjson"
        log.write_text(
            '{"timestamp":"2024-01-01T00:00:00Z","request_id":"r","edge_node_id":"e",'
            '"origin_id":"origin-api","path":"/f","cache_status":"HIT","status_code":200,'
            '"ttfb_ms":10.0,"bytes_served":512}\n'
        )
        with pytest.raises(ValueError):
            Aggregator(CdnParser(str(tmp_path))).query_events(str(log), limit=-3, page_token=0)

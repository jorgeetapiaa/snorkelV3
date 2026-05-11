"""Milestone 2: Timestamp normalization, missing field anchoring, cache miss classification."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from app.cache_check import is_miss
from app.ingest import materialize_requests
from app.origin_norm import should_anchor_unknown_origin
from app.parser import reset_stats
from app.time_norm import normalize_cdn_timestamp_iso
from app.ts_bridge import cdn_datetime_from_iso


class TestMilestone2:
    """Timestamp normalization, field anchoring, and cache status classification are correct."""

    def setup_method(self) -> None:
        reset_stats()

    def test_normalize_positive_offset(self) -> None:
        """A positive UTC offset must be converted to the correct UTC instant."""
        result = normalize_cdn_timestamp_iso("2024-01-15T15:30:00+05:30")
        assert result == "2024-01-15T10:00:00+00:00"

    def test_normalize_negative_offset(self) -> None:
        """A negative UTC offset must be converted to the correct UTC instant."""
        result = normalize_cdn_timestamp_iso("2024-01-15T02:00:00-08:00")
        assert result == "2024-01-15T10:00:00+00:00"

    def test_normalize_z_suffix(self) -> None:
        """A Z-suffix timestamp must normalize to +00:00 offset notation."""
        result = normalize_cdn_timestamp_iso("2024-06-01T12:00:00Z")
        assert result == "2024-06-01T12:00:00+00:00"

    def test_normalize_naive_timestamp(self) -> None:
        """A timestamp with no offset is treated as UTC."""
        result = normalize_cdn_timestamp_iso("2024-06-01T12:00:00")
        assert result == "2024-06-01T12:00:00+00:00"

    def test_normalize_empty_returns_empty(self) -> None:
        """An empty timestamp string must produce an empty string."""
        assert normalize_cdn_timestamp_iso("") == ""

    def test_normalize_whitespace_returns_empty(self) -> None:
        """A whitespace-only timestamp must produce an empty string."""
        assert normalize_cdn_timestamp_iso("   ") == ""

    def test_fractional_seconds_preserved_when_nonzero(self) -> None:
        """Sub-second precision must be included when the microsecond component is non-zero."""
        result = normalize_cdn_timestamp_iso("2024-01-01T00:00:00.500000Z")
        assert "." in result

    def test_whole_second_has_no_microseconds(self) -> None:
        """A timestamp with zero microseconds must not include a fractional second."""
        result = normalize_cdn_timestamp_iso("2024-01-01T00:00:00.000000Z")
        assert "." not in result

    def test_none_origin_anchors_to_unknown(self) -> None:
        """A None origin_id must be anchored to 'unknown-origin'."""
        assert should_anchor_unknown_origin(None) is True

    def test_empty_string_origin_anchors_to_unknown(self) -> None:
        """An empty-string origin_id must be anchored to 'unknown-origin'."""
        assert should_anchor_unknown_origin("") is True

    def test_whitespace_origin_anchors_to_unknown(self) -> None:
        """A whitespace-only origin_id must be anchored to 'unknown-origin'."""
        assert should_anchor_unknown_origin("   ") is True

    def test_valid_origin_not_anchored(self) -> None:
        """A non-blank origin_id must not be treated as unknown."""
        assert should_anchor_unknown_origin("origin-api") is False

    def test_miss_cache_status_is_miss(self) -> None:
        """A cache_status of exactly 'MISS' must be classified as a cache miss."""
        assert is_miss("MISS") is True

    def test_stale_is_not_miss(self) -> None:
        """A cache_status of 'STALE' must not be classified as a cache miss."""
        assert is_miss("STALE") is False

    def test_bypass_is_not_miss(self) -> None:
        """A cache_status of 'BYPASS' must not be classified as a cache miss."""
        assert is_miss("BYPASS") is False

    def test_hit_is_not_miss(self) -> None:
        """A cache_status of 'HIT' must not be classified as a cache miss."""
        assert is_miss("HIT") is False

    def test_ts_bridge_preserves_offset_conversion(self) -> None:
        """cdn_datetime_from_iso must return a UTC datetime for a normalized ISO string."""
        iso = "2024-01-15T10:00:00+00:00"
        dt = cdn_datetime_from_iso(iso)
        assert dt.tzinfo is not None
        assert dt == datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

    def test_missing_timestamp_anchors_to_epoch(self) -> None:
        """A materialized request with no timestamp must have ts set to the UTC epoch."""
        row: Dict[str, Any] = {
            "request_id": "r1", "edge_node_id": "e1", "origin_id": "origin-api",
            "path": "/", "cache_status": "HIT", "status_code": 200,
            "ttfb_ms": 10.0, "bytes_served": 512,
        }
        reqs = materialize_requests([row])
        assert reqs[0].ts == datetime.fromtimestamp(0, tz=timezone.utc)

    def test_null_origin_materializes_as_unknown(self) -> None:
        """A row with null origin_id must materialize with origin_id set to 'unknown-origin'."""
        row: Dict[str, Any] = {
            "timestamp": "2024-01-01T00:00:00Z", "request_id": "r1",
            "edge_node_id": "e1", "origin_id": None, "path": "/",
            "cache_status": "HIT", "status_code": 200, "ttfb_ms": 10.0, "bytes_served": 512,
        }
        reqs = materialize_requests([row])
        assert reqs[0].origin_id == "unknown-origin"

    def test_dynamic_fractional_tail_survives_normalization(self) -> None:
        """Microseconds present in the input must survive normalization round-trip."""
        raw = "2024-03-10T08:15:30.123456+00:00"
        result = normalize_cdn_timestamp_iso(raw)
        dt = cdn_datetime_from_iso(result)
        assert dt.microsecond == 123456

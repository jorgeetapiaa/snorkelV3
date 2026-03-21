"""Tests for milestone 2: Retrieve and Parse Data."""

import csv

import requests

from conftest import (
    API_BASE,
    CSV_PATH,
    EXPECTED_ACTIVE_USERS,
    EXPECTED_DB_ACTIVITY_COUNT,
    MALFORMED_USER_ID,
    _open_db,
)


def test_api_was_called_for_all_pages(run_export_program):
    """Verify program calls API pages rather than hardcoding output."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    count = r.json().get("users_request_count", 0)

    assert count >= 4, (
        "Program must fetch all pages and retry transient failures. "
        f"Request count was {count}; expected >= 4."
    )


def test_transient_error_retry_happened(run_export_program):
    """Verify transient API failures triggered at least one retry."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    stats = r.json()
    transient_count = stats.get("transient_error_count", 0)
    page_2_count = stats.get("page_2_request_count", 0)

    assert transient_count >= 1, (
        "API serves one transient error in baseline mode; program must recover via retries."
    )
    assert page_2_count >= 2, (
        "Program must retry page 2 after transient failure. "
        f"page_2_request_count={page_2_count}"
    )


def test_retry_uses_short_backoff(run_export_program):
    """Verify retry delay for transient errors uses a short non-zero backoff."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    stats = r.json()
    delay_ms = stats.get("page_2_retry_delay_ms")
    assert delay_ms is not None, "Retry delay metric must be reported by API stats."
    assert 50 <= delay_ms <= 2000, (
        "Retry for transient errors must use a short non-zero backoff. "
        f"Observed delay was {delay_ms}ms."
    )


def test_pagination_all_pages_fetched(run_export_program):
    """Verify active users from all pages are present in output."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        user_ids = {row["user_id"] for row in csv.DictReader(f)}

    expected = set(EXPECTED_ACTIVE_USERS)
    missing = expected - user_ids
    assert not missing, (
        f"All active users from all pages must be present. Missing: {missing}."
    )


def test_deduplicate_users_across_pages(run_export_program):
    """Verify users repeated on multiple API pages only appear once."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    user_ids = [row["user_id"] for row in rows]
    duplicates = [uid for uid in user_ids if user_ids.count(uid) > 1]
    assert not duplicates, (
        "Users appearing on multiple API pages must be deduplicated. "
        f"Found duplicate user_ids: {duplicates}"
    )
    rows_by_id = {row["user_id"]: row for row in rows}
    assert "u003" in rows_by_id, "u003 must be present after deduplication"
    assert int(rows_by_id["u003"]["login_count"]) == 2, (
        "u003 has two login events in logs; merged activities must be counted."
    )


def test_malformed_user_records_skipped(run_export_program):
    """Verify malformed user records are skipped instead of crashing or leaking into output."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = {row["user_id"]: row for row in csv.DictReader(f)}
    assert MALFORMED_USER_ID not in rows, (
        "Malformed user records should be skipped and must not appear in output."
    )


def test_malformed_log_lines_skipped(run_export_program):
    """Verify malformed log lines (invalid JSON, missing user_id or activity_type) are skipped."""
    with _open_db() as conn:
        activity_count = conn.execute("SELECT COUNT(*) FROM activities").fetchone()[0]
    assert activity_count == EXPECTED_DB_ACTIVITY_COUNT, (
        f"Malformed log lines must be skipped; expected {EXPECTED_DB_ACTIVITY_COUNT} activities, got {activity_count}"
    )

"""Tests for milestone 2: Aggregate and Enrich."""

import csv

import requests

from conftest import (
    API_BASE,
    CSV_PATH,
    EXPECTED_ACTIVE_USERS,
)


def test_api_was_called_for_all_users(run_export_program):
    """Verify program calls API for users rather than hardcoding output."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    count = r.json().get("user_request_count", 0)

    assert count >= 11, (
        "Program must fetch user metadata for all unique users from logs. "
        f"Request count was {count}; expected >= 11."
    )


def test_transient_error_retry_happened(run_export_program):
    """Verify transient API failures triggered at least one retry."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    stats = r.json()
    transient_count = stats.get("transient_error_count", 0)
    u010_count = stats.get("u010_request_count", 0)

    assert transient_count >= 1, (
        "API serves one transient error for u010 in baseline mode; program must recover via retries."
    )
    assert u010_count >= 2, (
        "Program must retry u010 lookup after transient failure. "
        f"u010_request_count={u010_count}"
    )


def test_retry_uses_short_backoff(run_export_program):
    """Verify retry delay for transient errors uses a short non-zero backoff."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    stats = r.json()
    delay_ms = stats.get("u010_retry_delay_ms")
    assert delay_ms is not None, "Retry delay metric must be reported by API stats."
    assert 50 <= delay_ms <= 2000, (
        "Retry for transient errors must use a short non-zero backoff. "
        f"Observed delay was {delay_ms}ms."
    )


def test_all_active_users_present(run_export_program):
    """Verify active users from logs are present in output."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        user_ids = {row["user_id"] for row in csv.DictReader(f)}

    expected = set(EXPECTED_ACTIVE_USERS)
    missing = expected - user_ids
    assert not missing, (
        f"All active users from logs must be present. Missing: {missing}."
    )


def test_no_duplicate_users(run_export_program):
    """Verify each user appears at most once in output."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    user_ids = [row["user_id"] for row in rows]
    duplicates = [uid for uid in user_ids if user_ids.count(uid) > 1]
    assert not duplicates, (
        "Each user must appear at most once. "
        f"Found duplicate user_ids: {duplicates}"
    )
    rows_by_id = {row["user_id"]: row for row in rows}
    assert "u010" in rows_by_id, "u010 must be present after successful retry"
    assert int(rows_by_id["u010"]["login_count"]) == 1, (
        "u010 has one login in logs; must be counted correctly."
    )


def test_malformed_log_lines_skipped(run_export_program):
    """Verify malformed log lines are skipped instead of crashing or leaking into output."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(EXPECTED_ACTIVE_USERS), (
        "Output must have correct user count; malformed log lines should be skipped."
    )

"""Tests for milestone 2: Retrieve and Parse Data."""

import csv
import os
import shutil
import subprocess

import pytest
import requests

from conftest import (
    API_BASE,
    CSV_PATH,
    EXPECTED_ACTIVE_USERS,
    MALFORMED_USER_ID,
    OUTPUT_DIR,
    PORT_429,
    SEED_DATA_PATH,
    SERVER_SCRIPT,
    _compile_and_run_java,
    _wait_for_server,
)


def test_api_was_called_for_all_pages(run_export_program):
    """Verify program calls API pages rather than hardcoding output."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    count = r.json().get("activities_request_count", 0)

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


def test_retry_contract_is_satisfied_without_timing_assertions(run_export_program):
    """Verify transient failures are retried and processing recovers without wall-clock assertions."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    stats = r.json()

    transient_count = stats.get("transient_error_count", 0)
    page_2_count = stats.get("page_2_request_count", 0)
    total_count = stats.get("activities_request_count", 0)

    assert transient_count >= 1, (
        "Expected at least one transient API failure to be injected by the verifier API."
    )
    assert page_2_count >= 2, (
        "Client must retry page 2 after transient failure; "
        f"observed page_2_request_count={page_2_count}."
    )
    assert total_count >= 4, (
        "Client should fetch all pages and recover from transient failure; "
        f"observed activities_request_count={total_count}."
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
    """Verify users repeated on multiple pages only appear once."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    user_ids = [row["user_id"] for row in rows]
    duplicates = [uid for uid in user_ids if user_ids.count(uid) > 1]
    assert not duplicates, (
        "Users appearing on multiple pages must be deduplicated. "
        f"Found duplicate user_ids: {duplicates}"
    )
    rows_by_id = {row["user_id"]: row for row in rows}
    assert "u003" in rows_by_id, "u003 must be present after deduplication"
    assert int(rows_by_id["u003"]["login_count"]) == 2, (
        "u003 appears on multiple pages and merged activities must be counted."
    )


def test_malformed_user_records_skipped(run_export_program):
    """Verify malformed user records are skipped instead of crashing or leaking into output."""
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = {row["user_id"]: row for row in csv.DictReader(f)}
    assert MALFORMED_USER_ID not in rows, (
        "Malformed user records should be skipped and must not appear in output."
    )


def test_429_retry_recovers(start_api_server):
    """Verify program retries and recovers after receiving a 429 rate-limit response."""
    env = os.environ.copy()
    env["PORT"] = str(PORT_429)
    env["API_MODE"] = "transient_429_once"
    env["API_SEED_PATH"] = SEED_DATA_PATH
    proc = subprocess.Popen(
        ["node", str(SERVER_SCRIPT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        cwd="/app",
        env=env,
    )

    try:
        base_429 = f"http://127.0.0.1:{PORT_429}"
        if not _wait_for_server(base=base_429):
            stderr = proc.stderr.read() if proc.stderr else ""
            pytest.fail(f"429-mode server failed to start: {stderr}")

        if OUTPUT_DIR.exists():
            shutil.rmtree(OUTPUT_DIR)

        run_env = os.environ.copy()
        run_env["API_BASE_URL"] = base_429
        result = _compile_and_run_java(env=run_env)

        assert result.returncode == 0, (
            f"Program must recover from 429 via retry. stderr: {result.stderr}"
        )

        r = requests.get(f"{base_429}/api/__stats", timeout=2)
        r.raise_for_status()
        stats = r.json()
        assert stats.get("transient_error_count", 0) >= 1, (
            "Server must have injected at least one 429 error."
        )
        assert stats.get("page_2_request_count", 0) >= 2, (
            "Program must retry page 2 after 429. "
            f"page_2_request_count={stats.get('page_2_request_count', 0)}"
        )
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

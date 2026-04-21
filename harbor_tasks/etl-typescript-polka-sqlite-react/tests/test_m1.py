"""Tests for milestone 1: Set Up API Connection."""

import os
import shutil
import subprocess

import pytest
import requests

from conftest import (
    API_BASE,
    OUTPUT_DIR,
    PORT_ALT,
    SEED_DATA_PATH,
    SERVER_SCRIPT,
    TS_FILE,
    _run_typescript,
    _wait_for_server,
)


def test_typescript_file_exists():
    """Verify the TypeScript source file exists at the required path."""
    assert TS_FILE.exists(), f"TypeScript file {TS_FILE} does not exist"


def test_health_endpoint_returns_status_ok_body(start_api_server):
    """GET /health must return JSON {"status": "ok"} per /app/api-contract.md."""
    r = requests.get(f"{API_BASE}/health", timeout=2)
    assert r.status_code == 200, f"GET /health must return 200, got {r.status_code}"
    body = r.json()
    assert body == {"status": "ok"}, (
        "/health body must equal {\"status\": \"ok\"} exactly per "
        f"/app/api-contract.md; got {body!r}"
    )


def test_pagination_clamps_below_one(start_api_server):
    """Page indices below 1 must clamp to 1 per /app/api-contract.md."""
    baseline = requests.get(f"{API_BASE}/api/activities?page=1", timeout=2)
    baseline.raise_for_status()
    baseline_body = baseline.json()

    for raw in ("0", "-3"):
        r = requests.get(f"{API_BASE}/api/activities?page={raw}", timeout=2)
        assert r.status_code == 200, (
            f"page={raw} must clamp to a valid page (200), got {r.status_code}"
        )
        body = r.json()
        assert body.get("page") == 1, (
            f"page={raw} must clamp to page 1; response.page was {body.get('page')!r}"
        )
        assert body.get("users") == baseline_body.get("users"), (
            f"page={raw} must return the same users payload as page=1."
        )


def test_pagination_clamps_above_total_pages(start_api_server):
    """Page indices above total_pages must clamp to total_pages per /app/api-contract.md."""
    first = requests.get(f"{API_BASE}/api/activities?page=1", timeout=2)
    first.raise_for_status()
    total_pages = first.json().get("total_pages")
    assert isinstance(total_pages, int) and total_pages >= 1, (
        f"total_pages must be a positive integer, got {total_pages!r}"
    )

    last = requests.get(
        f"{API_BASE}/api/activities?page={total_pages}", timeout=2
    )
    last.raise_for_status()
    last_body = last.json()

    over = requests.get(
        f"{API_BASE}/api/activities?page={total_pages + 99}", timeout=2
    )
    assert over.status_code == 200, (
        f"page>{total_pages} must clamp (200), got {over.status_code}"
    )
    over_body = over.json()
    assert over_body.get("page") == total_pages, (
        f"page>{total_pages} must clamp to {total_pages}; "
        f"response.page was {over_body.get('page')!r}"
    )
    assert over_body.get("users") == last_body.get("users"), (
        "Clamped over-range request must return the same users as the last page."
    )


def test_pagination_full_seed_uses_three_pages_with_page_size_two(start_api_server):
    """For a seed with at least six users total_pages must be 3 and interior pages return 2 logical users."""
    page1 = requests.get(f"{API_BASE}/api/activities?page=1", timeout=2)
    page1.raise_for_status()
    body1 = page1.json()
    assert body1.get("total_pages") == 3, (
        "Seed has at least six users so total_pages must be 3 per "
        f"/app/api-contract.md; got total_pages={body1.get('total_pages')!r}"
    )
    assert isinstance(body1.get("users"), list) and len(body1["users"]) == 2, (
        "Page 1 must contain exactly 2 logical user records per the page-size "
        f"rule in /app/api-contract.md; got {len(body1.get('users', []))} users."
    )


def test_api_connection_makes_request(run_export_program):
    """Verify program establishes connection by making at least one request to the API."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    count = r.json().get("activities_request_count", 0)

    assert count >= 1, (
        "Program must establish API connection by making at least one request. "
        f"Request count was {count}; expected >= 1."
    )


def test_api_base_url_honored(start_api_server):
    """Verify program honors API_BASE_URL and connects to alternate server."""
    if not TS_FILE.exists():
        pytest.fail(f"TypeScript source file not found: {TS_FILE}")

    env = os.environ.copy()
    env["PORT"] = str(PORT_ALT)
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
        alt_base = f"http://127.0.0.1:{PORT_ALT}"
        if not _wait_for_server(base=alt_base):
            stderr = proc.stderr.read() if proc.stderr else ""
            pytest.fail(f"Alt server failed to start: {stderr}")

        if OUTPUT_DIR.exists():
            shutil.rmtree(OUTPUT_DIR)

        run_env = os.environ.copy()
        run_env["API_BASE_URL"] = alt_base
        result = _run_typescript(env=run_env)

        assert result.returncode == 0, (
            f"Program must honor API_BASE_URL. stderr: {result.stderr}"
        )

        r = requests.get(f"{alt_base}/api/__stats", timeout=2)
        r.raise_for_status()
        alt_count = r.json().get("activities_request_count", 0)
        assert alt_count >= 1, (
            "Program must connect to API_BASE_URL server. "
            f"Alt request count was {alt_count}; expected >= 1."
        )
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

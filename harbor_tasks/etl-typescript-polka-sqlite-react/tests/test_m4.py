"""Tests for milestone 4: React UI renders the exported CSV via Polka."""

import re

import requests
from playwright.sync_api import expect, sync_playwright

from conftest import (
    API_BASE,
    EXPECTED_ACTIVE_USERS,
    UI_BASE,
    UI_CONFIG_FILE,
    UI_DIST_INDEX,
)


def test_ui_source_and_build_present():
    """UI source config and built assets must exist before browser checks."""
    assert UI_CONFIG_FILE.exists(), f"Expected UI config at {UI_CONFIG_FILE}"
    assert UI_DIST_INDEX.exists(), f"Expected built UI at {UI_DIST_INDEX}"


def test_csv_url_constant_was_set():
    """Agent must wire CSV_URL to an absolute API URL per /app/ui-contract.md."""
    content = UI_CONFIG_FILE.read_text(encoding="utf-8")
    assert "TODO" not in content, (
        "src/config.ts still contains the TODO placeholder. "
        "Set CSV_URL to the absolute Polka endpoint that serves "
        "/api/user-activity.csv (see /app/ui-contract.md)."
    )
    assert "/api/user-activity.csv" in content, (
        "CSV_URL must reference the /api/user-activity.csv endpoint."
    )
    assert re.search(r"https?://[^\s\"']+/api/user-activity\.csv", content), (
        "CSV_URL must be an absolute URL with scheme, host, and port pointing "
        "at the API origin (see /app/ui-contract.md). Path-only or relative "
        "values resolve against the dashboard's static origin and fail."
    )


def test_polka_serves_csv_endpoint(run_export_program):
    """Polka exposes /api/user-activity.csv and the CSV header is present."""
    r = requests.get(f"{API_BASE}/api/user-activity.csv", timeout=4)
    assert r.status_code == 200, (
        f"GET /api/user-activity.csv must return 200, got {r.status_code}: {r.text!r}"
    )
    assert r.headers.get("Content-Type", "").startswith("text/csv"), (
        f"Content-Type should be text/csv, got {r.headers.get('Content-Type')!r}"
    )
    assert "Access-Control-Allow-Origin" in r.headers, (
        "CSV endpoint must include CORS header for browser fetches."
    )
    first_line = r.text.splitlines()[0] if r.text else ""
    assert first_line.startswith("user_id,user_name"), (
        f"CSV header must start with user_id,user_name, got {first_line!r}"
    )


def test_ui_renders_csv_table(run_export_program, start_static_ui):
    """Browser loads the UI and renders one row per active user from the CSV."""
    expected_rows = len(EXPECTED_ACTIVE_USERS)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            page.goto(UI_BASE, wait_until="networkidle")
            expect(page.locator('[data-testid="status"]')).to_have_text(
                "ready", timeout=10000
            )
            expect(page.locator('[data-testid="row-count"]')).to_have_text(
                str(expected_rows), timeout=5000
            )

            for user_id in EXPECTED_ACTIVE_USERS:
                expect(page.locator(f'[data-testid="row-{user_id}"]')).to_have_count(
                    1, timeout=5000
                )

            login_u003 = page.locator(
                '[data-testid="row-u003"] [data-testid="cell-u003-login_count"]'
            )
            expect(login_u003).to_have_text("2", timeout=5000)

            name_u007 = page.locator(
                '[data-testid="row-u007"] [data-testid="cell-u007-user_name"]'
            )
            expect(name_u007).to_have_text("O'Brien, Jr.", timeout=5000)

            name_u012 = page.locator(
                '[data-testid="row-u012"] [data-testid="cell-u012-user_name"]'
            )
            expect(name_u012).to_have_text("Zoë Álvarez", timeout=5000)

            name_u008 = page.locator(
                '[data-testid="row-u008"] [data-testid="cell-u008-user_name"]'
            )
            expect(name_u008).to_have_text("", timeout=5000)
        finally:
            browser.close()


def test_ui_table_headers_match_csv(run_export_program, start_static_ui):
    """Header cells render in CSV column order."""
    expected_columns = [
        "user_id",
        "user_name",
        "login_count",
        "page_view_count",
        "download_count",
        "logout_count",
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            page.goto(UI_BASE, wait_until="networkidle")
            expect(page.locator('[data-testid="status"]')).to_have_text(
                "ready", timeout=10000
            )
            for column in expected_columns:
                expect(page.locator(f'[data-testid="header-{column}"]')).to_have_text(
                    column, timeout=5000
                )
        finally:
            browser.close()

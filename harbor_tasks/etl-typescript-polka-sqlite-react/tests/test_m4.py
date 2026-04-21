"""Tests for milestone 4: React UI renders the exported CSV via Polka."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
import requests
from playwright.sync_api import expect, sync_playwright

from conftest import (
    API_BASE,
    CSV_PATH,
    EXPECTED_ACTIVE_USERS,
    PORT_PRE_EXPORT,
    SEED_DATA_PATH,
    SERVER_SCRIPT,
    UI_BASE,
    UI_CONFIG_FILE,
    UI_DIR,
    UI_DIST_DIR,
    UI_DIST_INDEX,
    UI_PORT_PLACEHOLDER,
    _wait_for_http,
    _wait_for_server,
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


def test_csv_endpoint_returns_404_before_export_produces_file(start_api_server):
    """GET /api/user-activity.csv must return 404 until exporter writes the file.

    Verifies the documented behavior in /app/api-contract.md by temporarily
    moving the produced CSV aside, hitting the endpoint on a fresh server
    instance bound to a clean output directory state, and restoring the file.
    """
    backup = CSV_PATH.with_name(CSV_PATH.name + ".test_pre_export_backup")
    moved = False
    proc = None
    try:
        if CSV_PATH.exists():
            CSV_PATH.rename(backup)
            moved = True
        assert not CSV_PATH.exists(), (
            "Test setup failed: CSV file must be absent before this assertion."
        )

        env = os.environ.copy()
        env["PORT"] = str(PORT_PRE_EXPORT)
        env["API_SEED_PATH"] = SEED_DATA_PATH
        proc = subprocess.Popen(
            ["node", str(SERVER_SCRIPT)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            cwd="/app",
            env=env,
        )
        pre_export_base = f"http://127.0.0.1:{PORT_PRE_EXPORT}"
        if not _wait_for_server(base=pre_export_base, proc=proc):
            stderr = proc.stderr.read() if proc.stderr else ""
            pytest.fail(f"Pre-export server failed to start: {stderr}")

        r = requests.get(f"{pre_export_base}/api/user-activity.csv", timeout=4)
        assert r.status_code == 404, (
            "Per /app/api-contract.md GET /api/user-activity.csv must return "
            f"404 until the exporter has produced the file; got {r.status_code}: "
            f"{r.text!r}"
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if moved and backup.exists():
            backup.rename(CSV_PATH)


def test_built_bundle_reflects_current_csv_url_value():
    """Rebuild must propagate /app/ui/src/config.ts edits into /app/ui/dist.

    Reads the absolute CSV URL from src/config.ts and asserts the same string
    is present somewhere under /app/ui/dist. If the agent edited the source
    but did not run a build, the dist bundle still contains the original
    placeholder and this assertion fails, surfacing the missing rebuild.
    """
    src_text = UI_CONFIG_FILE.read_text(encoding="utf-8")
    match = re.search(r"https?://[^\s\"']+/api/user-activity\.csv", src_text)
    assert match, (
        "src/config.ts must contain an absolute CSV URL before this check; "
        "see /app/ui-contract.md."
    )
    expected_url = match.group(0)

    assert UI_DIST_DIR.exists(), f"Expected built UI directory at {UI_DIST_DIR}"
    found_in: Path | None = None
    for path in UI_DIST_DIR.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".js", ".html", ".mjs", ".cjs"}:
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if expected_url in content:
            found_in = path
            break

    assert found_in is not None, (
        f"Absolute CSV URL {expected_url!r} from /app/ui/src/config.ts was "
        "not found in any /app/ui/dist asset. Per /app/ui-contract.md the "
        "agent must rebuild /app/ui/dist after editing src/config.ts so the "
        "served bundle reflects the new value."
    )


@pytest.fixture(scope="module")
def placeholder_ui_dist():
    """Build a parallel dist with CSV_URL='TODO' and serve it on UI_PORT_PLACEHOLDER.

    Used to verify the documented non-ready behavior in /app/ui-contract.md
    without disturbing the agent's production /app/ui/dist build.
    """
    if not UI_CONFIG_FILE.exists():
        pytest.fail(f"Expected UI config at {UI_CONFIG_FILE}")

    original_config = UI_CONFIG_FILE.read_text(encoding="utf-8")
    tmp_root = Path(tempfile.mkdtemp(prefix="tb_ui_dist_todo_"))
    proc = None
    try:
        UI_CONFIG_FILE.write_text(
            'export const CSV_URL = "TODO";\n', encoding="utf-8"
        )
        build = subprocess.run(
            [
                "npm",
                "--prefix",
                str(UI_DIR),
                "run",
                "build",
                "--",
                "--outDir",
                str(tmp_root),
                "--emptyOutDir",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if build.returncode != 0:
            pytest.fail(
                "Failed to build placeholder UI bundle. "
                f"stdout: {build.stdout}\nstderr: {build.stderr}"
            )
    finally:
        UI_CONFIG_FILE.write_text(original_config, encoding="utf-8")

    try:
        proc = subprocess.Popen(
            [
                "python3",
                "-m",
                "http.server",
                str(UI_PORT_PLACEHOLDER),
                "--directory",
                str(tmp_root),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        base = f"http://127.0.0.1:{UI_PORT_PLACEHOLDER}"
        if not _wait_for_http(base, proc=proc):
            stderr = proc.stderr.read() if proc.stderr else ""
            pytest.fail(f"Placeholder UI server failed to start: {stderr}")
        yield base
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        shutil.rmtree(tmp_root, ignore_errors=True)


def test_ui_reports_non_ready_when_csv_url_is_placeholder(placeholder_ui_dist):
    """When CSV_URL is the 'TODO' placeholder the page must not report 'ready'.

    Per /app/ui-contract.md, while CSV_URL still contains the placeholder or
    any non-absolute value the dashboard reports a non-ready status and does
    not render the table. Verifies via a parallel build so the agent's
    production /app/ui/dist is left untouched.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            page.goto(placeholder_ui_dist, wait_until="networkidle")
            status_locator = page.locator('[data-testid="status"]')
            expect(status_locator).not_to_have_text("ready", timeout=10000)
            expect(page.locator('[data-testid="activity-table"]')).to_have_count(
                0, timeout=5000
            )
        finally:
            browser.close()

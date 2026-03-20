"""Tests for milestone 1: Parse Logs and Connect to API."""

import os
import shutil
import subprocess
import sys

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
    _setup_log_files,
    _wait_for_server,
)


def test_typescript_file_exists():
    """Verify the TypeScript source file exists at the required path."""
    assert TS_FILE.exists(), f"TypeScript file {TS_FILE} does not exist"


def test_api_connection_makes_request(run_export_program):
    """Verify program establishes connection by making at least one request to the API."""
    r = requests.get(f"{API_BASE}/api/__stats", timeout=2)
    r.raise_for_status()
    count = r.json().get("user_request_count", 0)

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
        [sys.executable, str(SERVER_SCRIPT)],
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

        _setup_log_files()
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
        alt_count = r.json().get("user_request_count", 0)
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

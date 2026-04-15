"""Shared fixtures for Gin job queue tests."""
import pytest
import requests
import time

BASE_URL = "http://localhost:8080"


@pytest.fixture(scope="session")
def api():
    """Return base URL after confirming server is up."""
    for _ in range(15):
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=2)
            if r.status_code == 200:
                return BASE_URL
        except requests.ConnectionError:
            time.sleep(1)
    pytest.fail("Server not reachable at " + BASE_URL)

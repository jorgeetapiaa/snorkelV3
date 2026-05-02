"""Tests for milestone 3. Run alone with: pytest tests/test_m3.py"""

from typing import Any

import pytest
from playwright.sync_api import sync_playwright

from common_minesweeper import UI_APP, UI_BASE, UI_DIST_INDEX, ledger_text

ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def publish_milestone3_report() -> None:
    """Print milestone 3 configuration and ledger summary."""
    print("\nminesweeper_m3 phase=react_ui")
    yield
    print("\nminesweeper_m3_ledger")
    print(ledger_text(ROWS))


class TestMilestone3:
    """Milestone 3: React UI renders and plays via API."""

    def test_react_ui_source_exists(self) -> None:
        """React UI source exists at /app/ui/src/App.tsx."""
        assert UI_APP.exists(), f"Expected React UI source file at {UI_APP}"

    def test_built_ui_exists(self) -> None:
        """Built UI exists at /app/ui/dist/index.html."""
        assert UI_DIST_INDEX.exists(), f"Expected built UI at {UI_DIST_INDEX}"

    def test_ui_renders_16x16_board(self, server, ui_server) -> None:
        """React UI renders a 16x16 board in the browser."""
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.wait_for_selector('[data-testid="new-game"]', timeout=7000)
            page.click('[data-testid="new-game"]')
            page.wait_for_selector('[data-testid="board"]', timeout=7000)
            cells = page.locator('[data-testid^="cell-"]').count()
            browser.close()
        assert cells == 256, f"Expected 256 board cells, found {cells}"

    def test_ui_hidden_cells_render_dot(self, server, ui_server) -> None:
        """React UI renders hidden cells with '.' before any moves."""
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.click('[data-testid="new-game"]')
            page.wait_for_selector('[data-testid="cell-0-0"]', timeout=7000)

            all_cells = page.locator('[data-testid^="cell-"]')
            total = all_cells.count()
            values = [all_cells.nth(index).inner_text().strip() for index in range(total)]
            browser.close()

        assert total == 256, f"Expected 256 board cells, found {total}"
        assert all(value == "." for value in values), "Hidden cells must render '.'"

    def test_ui_supports_reveal_and_flag_actions(self, server, ui_server) -> None:
        """React UI supports reveal and flag actions with visible state change."""
        from playwright.sync_api import expect

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.click('[data-testid="new-game"]')
            page.wait_for_selector('[data-testid="cell-0-0"]', timeout=7000)

            cell_loc = page.locator('[data-testid="cell-0-0"]')
            cell_loc.click()
            expect(cell_loc).not_to_have_text(".", timeout=5000)
            first_value = cell_loc.inner_text().strip()
            assert first_value in ("0","1","2","3","4","5","6","7","8"), \
                f"Revealed cell must render '0'-'8', got '{first_value}'"

            page.click('[data-testid="toggle-flag-mode"]')
            all_cells = page.locator('[data-testid^="cell-"]')
            total = all_cells.count()
            flagged_value = ""
            for index in range(total):
                cell = all_cells.nth(index)
                value = cell.inner_text().strip()
                if value == ".":
                    cell.click()
                    expect(cell).not_to_have_text(".", timeout=5000)
                    flagged_value = cell.inner_text().strip()
                    break
            browser.close()
        assert flagged_value != "", "Could not find a hidden cell to flag"
        assert flagged_value == "F", "Flag action should display F"

    def test_ui_uses_default_api_base_url_at_runtime(self, server, ui_server) -> None:
        """Built UI issues API requests to the default http://127.0.0.1:5000 base URL."""
        api_requests: list[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.on(
                "request",
                lambda request: api_requests.append(request.url)
                if "/games" in request.url or "/health" in request.url
                else None,
            )
            page.goto(UI_BASE, wait_until="networkidle")
            page.wait_for_selector('[data-testid="new-game"]', timeout=7000)
            page.click('[data-testid="new-game"]')
            page.wait_for_selector('[data-testid="board"]', timeout=7000)
            browser.close()

        assert api_requests, "UI must issue API requests after starting a new game"
        assert all(url.startswith("http://127.0.0.1:5000") for url in api_requests), (
            f"All API requests must hit the default 127.0.0.1:5000 base URL, "
            f"got: {api_requests}"
        )

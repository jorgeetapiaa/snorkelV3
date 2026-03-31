"""Tests for milestone 3. Run alone with: pytest tests/test_milestone_3.py"""

from playwright.sync_api import sync_playwright

from conftest import UI_APP, UI_BASE, UI_DIST_INDEX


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

    def test_ui_supports_reveal_and_flag_actions(self, server, ui_server) -> None:
        """React UI supports reveal and flag actions with visible state change."""
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.click('[data-testid="new-game"]')
            page.wait_for_selector('[data-testid="cell-0-0"]', timeout=7000)

            # Reveal a cell and verify it's no longer hidden.
            page.click('[data-testid="cell-0-0"]')
            page.wait_for_timeout(200)
            first_value = page.locator('[data-testid="cell-0-0"]').inner_text().strip()
            assert first_value not in ("", "."), "Reveal action should update cell display"

            # Toggle flag mode, flag a hidden cell, and verify visible marker.
            page.click('[data-testid="toggle-flag-mode"]')
            page.click('[data-testid="cell-0-1"]')
            page.wait_for_timeout(200)
            flagged_value = page.locator('[data-testid="cell-0-1"]').inner_text().strip()
            browser.close()
        assert flagged_value in ("F", "🚩"), "Flag action should display a visible flag marker"

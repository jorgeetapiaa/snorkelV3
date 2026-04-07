"""Tests for milestone 3. Run alone with: pytest tests/test_m3.py"""

from playwright.sync_api import expect, sync_playwright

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
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.click('[data-testid="new-game"]')
            page.wait_for_selector('[data-testid="cell-0-0"]', timeout=7000)

            # Reveal a cell and verify it's no longer hidden.
            first_cell = page.locator('[data-testid="cell-0-0"]')
            page.click('[data-testid="cell-0-0"]')
            expect(first_cell).not_to_have_text(".", timeout=5000)
            first_value = first_cell.inner_text().strip()
            assert first_value not in ("", "."), "Reveal action should update cell display"

            # Toggle flag mode, find a still-hidden cell, and flag it.
            page.click('[data-testid="toggle-flag-mode"]')
            all_cells = page.locator('[data-testid^="cell-"]')
            total = all_cells.count()
            flagged_value = ""
            for index in range(total):
                cell = all_cells.nth(index)
                value = cell.inner_text().strip()
                if value == ".":
                    cell.click()
                    expect(cell).to_have_text("F", timeout=5000)
                    flagged_value = cell.inner_text().strip()
                    break
            browser.close()
        assert flagged_value != "", "Could not find a hidden cell to flag"
        assert flagged_value == "F", "Flag action should display F"

    def test_ui_revealed_cells_render_valid_digits(self, server, ui_server) -> None:
        """Revealed cells show exactly one digit 0-8; other cells remain '.' or 'F'."""
        valid_values = {".", "F"} | {str(i) for i in range(9)}
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.click('[data-testid="new-game"]')
            cell = page.locator('[data-testid="cell-0-0"]')
            expect(cell).to_have_text(".", timeout=7000)

            cell.click()
            expect(cell).not_to_have_text(".", timeout=7000)

            all_cells = page.locator('[data-testid^="cell-"]')
            count = all_cells.count()
            revealed = 0
            for i in range(count):
                value = all_cells.nth(i).inner_text().strip()
                assert value in valid_values, f"Cell {i}: unexpected display value '{value}'"
                if value not in (".", "F"):
                    revealed += 1

            browser.close()
        assert revealed >= 1, "At least one cell should show a digit after reveal"

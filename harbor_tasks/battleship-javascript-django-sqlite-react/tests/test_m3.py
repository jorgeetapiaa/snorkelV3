"""Tests for milestone 3. Run alone with: pytest tests/test_m3.py"""

from pathlib import Path

from playwright.sync_api import sync_playwright

from conftest import API_BASE, UI_APP, UI_BASE, UI_DIST_INDEX, UI_GRID_CELL


class TestMilestone3:
    """Milestone 3: React UI with GridCell board and API demo."""

    def test_grid_cell_component_exists(self) -> None:
        """Starter includes GridCell component for board cells."""
        assert UI_GRID_CELL.exists(), f"Expected GridCell at {UI_GRID_CELL}"

    def test_react_app_source_exists(self) -> None:
        """React UI source exists at /app/ui/src/App.tsx."""
        assert UI_APP.exists(), f"Expected React UI source file at {UI_APP}"

    def test_app_imports_grid_cell(self) -> None:
        """App composes GridCell for the board."""
        content = UI_APP.read_text(encoding="utf-8")
        assert "GridCell" in content

    def test_built_ui_exists(self) -> None:
        """Built UI exists at /app/ui/dist/index.html."""
        assert UI_DIST_INDEX.exists(), f"Expected built UI at {UI_DIST_INDEX}"

    def test_ui_renders_10x10_board(self, server, ui_server) -> None:
        """React UI renders 100 target cells after run-demo."""
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.wait_for_selector('[data-testid="run-demo"]', timeout=7000)
            page.click('[data-testid="run-demo"]')
            page.wait_for_selector('[data-testid="board"]', timeout=15000)
            page.wait_for_timeout(500)
            cells = page.locator('[data-testid^="cell-"]').count()
            browser.close()
        assert cells == 100, f"Expected 100 board cells, found {cells}"

    def test_ui_unknown_cells_show_dot_before_demo(self, server, ui_server) -> None:
        """All cells show '.' before run-demo."""
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.wait_for_selector('[data-testid="cell-0-0"]', timeout=7000)
            all_cells = page.locator('[data-testid^="cell-"]')
            total = all_cells.count()
            values = [all_cells.nth(i).inner_text().strip() for i in range(total)]
            browser.close()
        assert total == 100
        assert all(v == "." for v in values), "Cells must show '.' before demo"

    def test_run_demo_updates_cells_with_hit_miss_symbols(self, server, ui_server) -> None:
        """After run-demo, at least one cell shows X (hit/sink) and the grid is not all dots."""
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(UI_BASE, wait_until="networkidle")
            page.click('[data-testid="run-demo"]')
            page.wait_for_selector('[data-testid="board"]', timeout=15000)
            page.wait_for_timeout(800)
            all_cells = page.locator('[data-testid^="cell-"]')
            total = all_cells.count()
            values = [all_cells.nth(i).inner_text().strip() for i in range(total)]
            browser.close()
        assert total == 100
        assert any(v == "X" for v in values), "After demo, at least one hit should show X"
        assert not all(v == "." for v in values), "After demo, board must reflect shots"

    def test_ui_references_api_base_url_contract(self) -> None:
        """App.tsx defines API_BASE_URL and default local API URL."""
        content = Path("/app/ui/src/App.tsx").read_text(encoding="utf-8")
        assert "API_BASE_URL" in content
        assert "http://127.0.0.1:5000" in content

    def test_run_demo_issues_http_to_api(self, server, ui_server) -> None:
        """Run demo must perform real HTTP requests to the API origin (not only local DOM stubs)."""
        api_host = API_BASE.replace("http://", "").rstrip("/")
        seen: list[str] = []

        def _capture(request) -> None:
            seen.append(request.url)

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.on("request", _capture)
            page.goto(UI_BASE, wait_until="networkidle")
            page.wait_for_selector('[data-testid="run-demo"]', timeout=7000)
            page.click('[data-testid="run-demo"]')
            page.wait_for_selector('[data-testid="board"]', timeout=15000)
            page.wait_for_timeout(500)
            browser.close()
        api_urls = [u for u in seen if api_host in u]
        assert len(api_urls) >= 4, f"Expected multiple API requests to {API_BASE}, got {api_urls!r}"
        joined = " ".join(api_urls)
        assert "/register" in joined, "Run demo should POST to /register on the API"
        assert "/games" in joined, "Run demo should call /games on the API"

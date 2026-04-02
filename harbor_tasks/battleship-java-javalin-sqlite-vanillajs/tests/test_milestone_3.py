"""Tests for milestone 3. Run alone with: pytest tests/test_milestone_3.py"""

import subprocess

from conftest import UI_INDEX


class TestMilestone3:
    """Milestone 3: Vanilla JS Web UI."""

    def test_ui_file_exists(self) -> None:
        """Web UI entry point exists at /app/ui/index.html."""
        assert UI_INDEX.exists(), f"Expected UI file at {UI_INDEX}"

    def test_ui_contains_board_grid(self) -> None:
        """UI contains code to generate a 10x10 board grid with data-testid cell attributes."""
        assert UI_INDEX.exists(), f"Expected UI file at {UI_INDEX}"
        content = UI_INDEX.read_text(encoding="utf-8", errors="ignore")
        has_static_cells = all(f"cell-{r}-{c}" in content for r in range(10) for c in range(10))
        has_js_generation = "cell-" in content and "data-testid" in content and "10" in content
        assert has_static_cells or has_js_generation, (
            "UI must contain 100 cell data-testid attributes (cell-0-0 through cell-9-9) "
            "either statically or via JS generation"
        )

    def test_ui_has_board_container(self) -> None:
        """UI has a board container with data-testid board."""
        assert UI_INDEX.exists()
        content = UI_INDEX.read_text(encoding="utf-8", errors="ignore")
        assert 'data-testid="board"' in content, (
            "UI must have a board container with data-testid=\"board\""
        )

    def test_ui_has_new_game_control(self) -> None:
        """UI has a new-game button with data-testid new-game."""
        assert UI_INDEX.exists()
        content = UI_INDEX.read_text(encoding="utf-8", errors="ignore")
        assert 'data-testid="new-game"' in content, (
            "UI must have a new-game control with data-testid=\"new-game\""
        )

    def test_ui_references_api_url(self) -> None:
        """UI references API_BASE_URL or the default API URL."""
        assert UI_INDEX.exists()
        content = UI_INDEX.read_text(encoding="utf-8", errors="ignore")
        has_env_ref = "API_BASE_URL" in content
        has_default = "http://127.0.0.1:5000" in content or "localhost:5000" in content
        assert has_env_ref or has_default, (
            "UI must reference API_BASE_URL or default to http://127.0.0.1:5000"
        )

    def test_ui_serves_via_http(self) -> None:
        """UI file can be served and responds to HTTP requests."""
        assert UI_INDEX.exists()
        import httpx

        proc = subprocess.Popen(
            ["python3", "-m", "http.server", "3099", "--directory", "/app/ui"],
            cwd="/app",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            import time

            deadline = time.time() + 5.0
            served = False
            while time.time() < deadline:
                try:
                    r = httpx.get("http://127.0.0.1:3099/index.html", timeout=1.0)
                    if r.status_code == 200:
                        served = True
                        assert "board" in r.text.lower() or "cell" in r.text.lower(), (
                            "Served UI must contain board or cell references"
                        )
                        break
                except Exception:
                    pass
                time.sleep(0.3)
            assert served, "UI must be servable via HTTP"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except Exception:
                proc.kill()

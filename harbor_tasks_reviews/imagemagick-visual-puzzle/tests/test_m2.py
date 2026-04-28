"""Milestone 2 tests for the live round server and puzzle UI."""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from helpers import GENERATED_DIR, expected_manifest, fetch_json, reset_generated_round, start_server


class TestMilestone2:
    """Validate the live rebuild path, API contract, and playable browser UI."""

    def test_server_rebuilds_generated_round_and_serves_current_manifest(self) -> None:
        """The server should rebuild missing assets and return the current round manifest."""
        port = 4321
        reset_generated_round()

        with start_server(port):
            assert fetch_json(f"http://127.0.0.1:{port}/healthz") == {"ok": True}

            manifest = fetch_json(f"http://127.0.0.1:{port}/api/round")
            assert "round" not in manifest
            assert manifest == expected_manifest(GENERATED_DIR)

            manifest_path = GENERATED_DIR / "round.json"
            manifest_path.unlink()
            assert not manifest_path.exists()

            rebuilt_from_missing_manifest = fetch_json(f"http://127.0.0.1:{port}/api/round")
            assert rebuilt_from_missing_manifest == expected_manifest(GENERATED_DIR)
            assert manifest_path.exists()

            missing_tile = Path(manifest["tiles"][0]["assetPath"])
            missing_tile.unlink()
            assert not missing_tile.exists()

            rebuilt = fetch_json(f"http://127.0.0.1:{port}/api/round")
            assert rebuilt == expected_manifest(GENERATED_DIR)
            assert missing_tile.exists()

    def test_browser_ui_tracks_swaps_score_timer_and_solved_state(self) -> None:
        """The browser puzzle should use real tiles and lock after the solved state is reached."""
        port = 4322
        reset_generated_round()

        with start_server(port):
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")

                expect(page.locator('[data-testid="board"]')).to_be_visible()
                expect(page.locator('[data-testid="board"] .tile')).to_have_count(9)

                assert page.locator("#moves").text_content() == "0"
                assert page.locator("#score").text_content() == "500"
                assert page.locator("#timer").text_content() == "90"
                assert page.locator('[data-tile-id="tile-01"]').get_attribute("data-slot") == "0-1"
                assert page.locator('[data-tile-id="tile-01"] img').get_attribute("src") == "/generated/round/tile-01.png"

                page.wait_for_function(
                    "() => Number(document.querySelector('#timer')?.textContent) <= 89",
                    timeout=4000,
                )

                page.locator('[data-tile-id="tile-01"]').click()
                page.locator('[data-tile-id="tile-02"]').click()
                assert page.locator("#moves").text_content() == "1"
                assert page.locator("#score").text_content() == "475"
                assert page.locator('[data-tile-id="tile-01"]').get_attribute("data-slot") == "0-0"
                assert page.locator('[data-tile-id="tile-02"]').get_attribute("data-slot") == "0-1"

                page.locator('[data-tile-id="tile-05"]').click()
                page.locator('[data-tile-id="tile-06"]').click()
                page.locator('[data-tile-id="tile-07"]').click()
                page.locator('[data-tile-id="tile-09"]').click()

                expect(page.locator("#status")).to_have_text("Solved Aurora Archive")
                assert page.locator("#moves").text_content() == "3"
                assert page.locator("#score").text_content() == "425"

                timer_after_solve = page.locator("#timer").text_content()
                page.wait_for_timeout(1300)
                assert page.locator("#timer").text_content() == timer_after_solve

                assert page.locator('[data-tile-id="tile-03"]').is_disabled()
                assert page.locator('[data-tile-id="tile-04"]').is_disabled()
                assert page.locator("#moves").text_content() == "3"
                assert page.locator('[data-tile-id="tile-03"]').get_attribute("data-slot") == "0-2"
                assert page.locator('[data-tile-id="tile-04"]').get_attribute("data-slot") == "1-0"

                browser.close()

    def test_browser_ui_freezes_when_the_move_limit_is_reached(self) -> None:
        """The browser puzzle should lock with the move-limit status after 12 unsolved swaps."""
        port = 4323
        reset_generated_round()

        with start_server(port):
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")

                expect(page.locator('[data-testid="board"]')).to_be_visible()

                for _ in range(12):
                    page.locator('[data-tile-id="tile-01"]').click()
                    page.locator('[data-tile-id="tile-02"]').click()

                expect(page.locator("#status")).to_have_text("Move limit reached")
                assert page.locator("#moves").text_content() == "12"
                assert page.locator("#score").text_content() == "200"

                timer_after_lock = page.locator("#timer").text_content()
                page.wait_for_timeout(1300)
                assert page.locator("#timer").text_content() == timer_after_lock

                assert page.locator('[data-tile-id="tile-01"]').is_disabled()
                assert page.locator('[data-tile-id="tile-02"]').is_disabled()

                browser.close()

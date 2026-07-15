"""Behavioral verifier for the hidden bazaar season game."""

from __future__ import annotations

from pathlib import Path

import pytest

from bazaar_replay import (
    APP_ROOT,
    TEST_ROOT,
    assert_protected_assets,
    invoke_player,
    load_json,
    replay_plan,
)

CASE_FILES = sorted((TEST_ROOT / "route_cases").glob("*.json"))


def _case_name(path: Path) -> str:
    """Use each scenario filename as a readable parametrized test id."""
    return path.stem


class TestBazaarPlayer:
    """Verify that the player wins varied hidden caravan seasons."""

    def test_published_assets_and_player_location(self) -> None:
        """The protected game stays intact and the documented player exists."""
        assert_protected_assets()
        player = APP_ROOT / "caravan-player.mjs"
        assert player.is_file(), "missing /app/caravan-player.mjs"

    @pytest.mark.parametrize("scenario_path", CASE_FILES, ids=_case_name)
    def test_hidden_market_route_is_legal_and_profitable(
        self,
        scenario_path: Path,
    ) -> None:
        """Each hidden season ends legally with empty cargo above its coin floor."""
        scenario = load_json(scenario_path)
        itinerary = invoke_player(scenario)
        summary = replay_plan(scenario, itinerary)
        assert summary["final_coins"] >= scenario["minimum_final_coins"], (
            f"{scenario['scenario_id']} ended with {summary['final_coins']} coins, "
            f"below the required {scenario['minimum_final_coins']}"
        )

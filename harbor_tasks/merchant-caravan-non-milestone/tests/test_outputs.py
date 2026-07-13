"""Behavioral verifier for the standalone caravan route planner."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from bazaar_replay import (
    APP_ROOT,
    TEST_ROOT,
    assert_protected_assets,
    invoke_planner,
    load_json,
    replay_plan,
)

CASE_FILES = sorted((TEST_ROOT / "route_cases").glob("*.json"))


def _case_name(path: Path) -> str:
    """Use each scenario filename as a readable parametrized test id."""
    return path.stem


class TestCaravanPlanCLI:
    """Verify the planner contract and its merchant-ledger outcomes."""

    def test_published_assets_and_cli_location(self) -> None:
        """The protected rulebook stays intact and the documented executable exists."""
        assert_protected_assets()
        planner = APP_ROOT / "bin" / "caravan-plan"
        assert planner.is_file(), "missing /app/bin/caravan-plan"
        assert os.access(planner, os.X_OK), "/app/bin/caravan-plan is not executable"

    @pytest.mark.parametrize("scenario_path", CASE_FILES, ids=_case_name)
    def test_hidden_market_route_is_legal_and_profitable(
        self,
        scenario_path: Path,
        tmp_path: Path,
    ) -> None:
        """Each unseen market graph yields a legal, liquidated plan above its broad coin floor."""
        scenario = load_json(scenario_path)
        output_path = tmp_path / f"{scenario_path.stem}.itinerary.json"
        itinerary = invoke_planner(scenario_path, output_path)
        summary = replay_plan(scenario, itinerary)
        assert summary["final_coins"] >= scenario["minimum_final_coins"], (
            f"{scenario['scenario_id']} ended with {summary['final_coins']} coins, "
            f"below the required {scenario['minimum_final_coins']}"
        )

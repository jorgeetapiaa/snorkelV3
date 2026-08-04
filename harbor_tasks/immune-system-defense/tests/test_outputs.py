"""Behavioral verifier for the persistent immune defense journal."""

from __future__ import annotations

import pytest
from vessel_journal import (
    APP_ROOT,
    SCENARIO_FILES,
    SCENARIO_IDS,
    assert_protected_assets,
    load_journal,
    load_json,
    replay_scenario,
)


class TestImmuneCommander:
    """Verify all published scenarios were legally defended."""

    def test_journal_exists_and_uses_known_scenarios(self) -> None:
        """The persistent journal must contain moves only for published scenarios."""
        moves = load_journal()
        assert moves, "the immune journal is empty"
        assert {move["scenario_id"] for move in moves} == set(SCENARIO_IDS), (
            "the journal must play every published scenario"
        )

    def test_published_game_assets_are_unchanged(self) -> None:
        """The terminal game, scenarios, and manual must retain their original bytes."""
        assert_protected_assets()

    @pytest.mark.parametrize("scenario_id", SCENARIO_IDS)
    def test_scenario_survives_and_meets_score(self, scenario_id: str) -> None:
        """Each host must clear every wave without organ failure and meet its score target."""
        assert_protected_assets()
        scenario = load_json(APP_ROOT / SCENARIO_FILES[scenario_id])
        state = replay_scenario(scenario, load_journal())
        assert_protected_assets()

        assert state["status"] == "complete", f"{scenario_id} is unfinished: {state}"
        assert state["end_reason"] == "pathogen_cleared", (
            f"{scenario_id} ended with {state['end_reason']}"
        )
        assert state["wave"] == len(scenario["waves"]), (
            f"{scenario_id} did not survive every wave"
        )
        assert state["organ"]["integrity"] > 0, (
            f"{scenario_id} ended with organ failure: {state['organ']}"
        )
        assert state["score"] >= scenario["minimum_score"], (
            f"{scenario_id} scored {state['score']}, below {scenario['minimum_score']}"
        )

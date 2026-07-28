"""Behavioral verifier for the dragon hatchery keeper game."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from hatchery_probe import (
    APP_ROOT,
    TEST_ROOT,
    assert_protected_assets,
    keeper_can_read,
    keeper_can_write,
    load_json,
    replay_hidden_campaign,
)

CAMPAIGNS: list[dict[str, Any]] = load_json(TEST_ROOT / "hidden_campaigns.json")


def _campaign_id(campaign: dict[str, Any]) -> str:
    """Use the campaign identifier as the parametrized test name."""
    return str(campaign["campaign_id"])


class TestDragonHatcheryPolicy:
    """Verify that one policy raises dragons across varied hidden campaigns."""

    def test_replay_account_is_isolated_from_verifier_state(self) -> None:
        """The account that runs the policy cannot read hidden data or alter protected state."""
        assert not keeper_can_read(TEST_ROOT / "hidden_campaigns.json"), (
            "the replay account can read the hidden campaigns"
        )
        assert not keeper_can_read(TEST_ROOT / "test_outputs.py"), (
            "the replay account can read the verifier source"
        )
        assert not keeper_can_write(APP_ROOT / "hatchery" / "engine.mjs"), (
            "the replay account can modify a protected game asset"
        )
        assert not keeper_can_write(APP_ROOT / "tools" / "replay-hatchery.mjs"), (
            "the replay account can modify the replay tool"
        )
        assert not keeper_can_write(Path("/logs/verifier")), (
            "the replay account can write verifier output"
        )

    def test_policy_exists_and_game_assets_are_unchanged(self) -> None:
        """The documented policy exists while the published game remains intact."""
        assert_protected_assets()
        assert (APP_ROOT / "hatchery-policy.mjs").is_file()

    @pytest.mark.parametrize("campaign", CAMPAIGNS, ids=_campaign_id)
    def test_hidden_campaign_reaches_hatchery_triumph(
        self,
        campaign: dict[str, Any],
    ) -> None:
        """Every hidden season keeps all dragons alive and clears its hatch and score goals."""
        result = replay_hidden_campaign(campaign)

        assert result["campaign_id"] == campaign["campaign_id"]
        assert result["end_reason"] == "hatchery_triumphant"
        assert result["days_completed"] == campaign["days"]
        assert result["dragons_alive"] == len(campaign["dragons"]) + result["eggs_hatched"]
        assert result["eggs_hatched"] >= campaign["target_hatchlings"]
        assert result["score"] >= campaign["target_score"]
        assert len(result["trace"]) == campaign["days"]

    def test_game_assets_remain_unchanged_after_all_replays(self) -> None:
        """The published game assets still match their digests after every campaign runs."""
        assert_protected_assets()

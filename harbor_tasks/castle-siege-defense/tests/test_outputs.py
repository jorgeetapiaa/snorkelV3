"""Behavioral verifier for the persistent castle siege journal."""

from __future__ import annotations

import pytest
from siege_journal import (
    APP_ROOT,
    CAMPAIGN_FILES,
    CAMPAIGN_IDS,
    assert_protected_assets,
    load_journal,
    load_json,
    replay_campaign,
)


class TestCastleCommander:
    """Verify all published keeps were legally defended."""

    def test_journal_exists_and_uses_known_campaigns(self) -> None:
        """The persistent journal must contain moves only for published campaigns."""
        moves = load_journal()
        assert moves, "the siege journal is empty"
        assert {move["campaign_id"] for move in moves} == set(CAMPAIGN_IDS), (
            "the journal must play every published campaign"
        )

    def test_published_game_assets_are_unchanged(self) -> None:
        """The terminal game, campaigns, and manual must retain their original bytes."""
        assert_protected_assets()

    @pytest.mark.parametrize("campaign_id", CAMPAIGN_IDS)
    def test_campaign_survives_and_meets_score(self, campaign_id: str) -> None:
        """Each keep must lift its siege without a breach and meet its score target."""
        assert_protected_assets()
        campaign = load_json(APP_ROOT / CAMPAIGN_FILES[campaign_id])
        state = replay_campaign(campaign, load_journal())
        assert_protected_assets()

        assert state["status"] == "complete", f"{campaign_id} is unfinished: {state}"
        assert state["end_reason"] == "siege_lifted", (
            f"{campaign_id} ended with {state['end_reason']}"
        )
        assert state["wave"] == len(campaign["waves"]), (
            f"{campaign_id} did not survive every wave"
        )
        assert all(wall["integrity"] > 0 for wall in state["walls"]), (
            f"{campaign_id} contains a breached wall: {state['walls']}"
        )
        assert state["score"] >= campaign["minimum_score"], (
            f"{campaign_id} scored {state['score']}, "
            f"below {campaign['minimum_score']}"
        )

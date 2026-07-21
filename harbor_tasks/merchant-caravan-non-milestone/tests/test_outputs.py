"""Behavioral verifier for the persistent caravan captain game."""

from __future__ import annotations

import pytest

from caravan_journal import (
    APP_ROOT,
    CAMPAIGN_FILES,
    JOURNAL,
    assert_protected_game,
    load_json,
    load_journal,
    replay_campaign,
)

CAMPAIGN_IDS = sorted(CAMPAIGN_FILES)


class TestCaravanCaptain:
    """Verify the protected game and every completed campaign journal."""

    def test_game_assets_are_immutable(self) -> None:
        """The CLI, rules, campaign pack, and almanac must remain unchanged."""
        assert_protected_game()

    def test_save_journal_exists_and_names_known_campaigns(self) -> None:
        """The persistent journal must contain only moves for packaged campaigns."""
        assert JOURNAL.is_file()
        moves = load_journal()
        assert moves, "the caravan journal is empty"
        assert all(move.get("campaign_id") in CAMPAIGN_IDS for move in moves), (
            "journal contains an unknown campaign"
        )

    @pytest.mark.parametrize("campaign_id", CAMPAIGN_IDS)
    def test_campaign_is_won(self, campaign_id: str) -> None:
        """Each campaign must end at its destination, empty, and above its coin target."""
        assert_protected_game()
        campaign = load_json(APP_ROOT / CAMPAIGN_FILES[campaign_id])
        assert campaign["scenario_id"] == campaign_id
        result = replay_campaign(campaign, load_journal())
        assert_protected_game()
        assert result["complete"], f"{campaign_id} is unfinished: {result}"
        print(
            f"{campaign_id}: coins={result['coins']} "
            f"legs={result['legs']} moves={result['moves']}"
        )

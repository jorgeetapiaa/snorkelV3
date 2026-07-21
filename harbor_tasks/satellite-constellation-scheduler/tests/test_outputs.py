"""Behavioral verifier for the constellation campaign game."""

from __future__ import annotations

from typing import Any

import pytest

from constellation_probe import (
    MissionCase,
    assert_hidden_missions,
    assert_player_exists,
    assert_protected_assets,
    load_missions,
    replay_mission,
)

CASES = load_missions()


def _case_id(case: Any) -> str:
    """Build readable pytest ids from hidden campaign labels."""
    return case.label if isinstance(case, MissionCase) else str(case)


class TestConstellationGame:
    """Verify player presence, protected game board, and hidden campaign victories."""

    def test_player_exists(self) -> None:
        """The required per-epoch constellation player must exist."""
        assert_player_exists()

    def test_published_game_board_is_immutable(self) -> None:
        """The engine, handbook, schemas, and practice campaigns stay unchanged."""
        assert_protected_assets()
        assert_hidden_missions()

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_hidden_campaign_is_victorious(self, case: MissionCase) -> None:
        """Every hidden campaign wins fleet_victorious and clears its score floor."""
        result = replay_mission(case)
        assert result["status"] == "complete"
        assert result["end_reason"] == "fleet_victorious", (
            f"{case.label} failed: {result}"
        )
        assert result["mandatory_downlinked"] == case.mandatory_total
        assert result["score"] >= case.minimum_score
        print(
            f"{case.label}: score={result['score']} link={result['link_score']} "
            f"mandatory={result['mandatory_downlinked']}/{result['mandatory_total']}"
        )

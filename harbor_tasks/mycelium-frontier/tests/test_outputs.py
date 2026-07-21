"""Behavioral verifier for the mycelium frontier game."""

from __future__ import annotations

from typing import Any

import pytest

from frontier_probe import (
    CampaignCase,
    assert_hidden_campaigns,
    assert_player_exists,
    assert_protected_frontier,
    load_campaigns,
    replay_campaign,
)

CASES = load_campaigns()


def _case_id(case: Any) -> str:
    """Build readable pytest ids from hidden campaign labels."""
    return case.label if isinstance(case, CampaignCase) else str(case)


class TestMyceliumFrontier:
    """Verify player presence, protected assets, and hidden campaign victories."""

    def test_player_exists(self) -> None:
        """The required one-shot frontier player must exist."""
        assert_player_exists()

    def test_published_frontier_is_immutable(self) -> None:
        """The engine, schemas, handbook, campaign, and examples stay unchanged."""
        assert_protected_frontier()
        assert_hidden_campaigns()

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_hidden_frontier_fruits(self, case: CampaignCase) -> None:
        """Every hidden season keeps all required roots and clears its score floor."""
        result = replay_campaign(case)
        assert result["status"] == "complete"
        assert result["end_reason"] == "frontier_fruited", (
            f"{case.label} did not fruit: {result}"
        )
        assert result["roots_held"] == case.roots_required
        assert result["score"] >= case.minimum_score
        print(
            f"{case.label}: score={result['score']} fruit={result['fruit_score']} "
            f"patches={result['patches_held']} roots={result['roots_held']}"
        )

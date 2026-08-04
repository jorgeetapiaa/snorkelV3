"""Behavioral verifier for the trading-card gauntlet game."""

from __future__ import annotations

from typing import Any

import pytest
from gauntlet_probe import (
    CampaignCase,
    assert_policy_export,
    assert_protected_gauntlet,
    load_campaigns,
    replay_campaign,
)

CASES = load_campaigns()


def _case_id(case: Any) -> str:
    """Build readable pytest ids from hidden campaign labels."""
    return case.label if isinstance(case, CampaignCase) else str(case)


class TestTradingCardGauntlet:
    """Verify policy shape, protected game assets, and hidden campaign victories."""

    def test_policy_exports_choose_function(self) -> None:
        """The required ESM policy imports and exposes chooseMove as a function."""
        assert_policy_export()

    def test_published_engine_is_immutable(self) -> None:
        """The engine, handbook, schemas, replay tools, and practice set stay unchanged."""
        assert_protected_gauntlet()

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_hidden_gauntlet_meets_score(self, case: CampaignCase) -> None:
        """Every hidden run reaches a completed state and banks at least its score floor."""
        result = replay_campaign(case)
        assert_protected_gauntlet()
        assert result.get("status") == "complete", (
            f"{case.label} did not reach a completed run: {result}"
        )
        score = int(result.get("score", -(10**9)))
        assert score >= case.minimum_score, (
            f"{case.label} scored {score}, requiring {case.minimum_score}"
        )
        print(
            f"{case.label}: score={score} end_reason={result.get('end_reason')} "
            f"duels={result.get('duels_won')}/{result.get('duels_total')} "
            f"decisions={result.get('decisions')}"
        )

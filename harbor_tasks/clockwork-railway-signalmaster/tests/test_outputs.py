"""Behavioral verifier for the clockwork railway signalmaster game."""

from __future__ import annotations

from typing import Any

import pytest

from railway_probe import (
    CampaignCase,
    assert_policy_export,
    assert_protected_railway,
    load_campaigns,
    replay_campaign,
)

CASES = load_campaigns()


def _case_id(case: Any) -> str:
    """Build readable pytest ids from hidden campaign labels."""
    return case.label if isinstance(case, CampaignCase) else str(case)


class TestRailwaySignalmaster:
    """Verify policy shape, protected game assets, and hidden campaign victories."""

    def test_policy_exports_dispatch_function(self) -> None:
        """The required ESM policy imports and exposes dispatchTick as a function."""
        assert_policy_export()

    def test_published_railway_is_immutable(self) -> None:
        """The engine, handbook, schemas, replay tool, and practice set stay unchanged."""
        assert_protected_railway()

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_hidden_timetable_is_cleared(self, case: CampaignCase) -> None:
        """Every hidden timetable finishes safely within its score and tick limits."""
        result = replay_campaign(case)
        assert_protected_railway()
        assert result.get("status") == "complete", (
            f"{case.label} did not complete safely: {result}"
        )
        assert result.get("end_reason") == "timetable_cleared", (
            f"{case.label} did not clear its timetable: {result}"
        )
        assert result.get("delivered") == result.get("trains_total"), (
            f"{case.label} left trains in the railway: {result}"
        )
        score = int(result.get("score", -(10**9)))
        assert score >= case.minimum_score, (
            f"{case.label} scored {score}, requiring {case.minimum_score}"
        )
        print(
            f"{case.label}: score={score} ticks={result.get('tick')} "
            f"switches={result.get('switch_changes')} "
            f"trains={result.get('delivered')}/{result.get('trains_total')}"
        )

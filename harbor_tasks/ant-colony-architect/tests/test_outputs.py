"""Behavioral verifier for the in-process ant colony policy module."""

from __future__ import annotations

from typing import Any

import pytest

from burrow_probe import (
    CampaignCase,
    assert_policy_export,
    assert_protected_field,
    load_campaigns,
    replay_campaign,
)

CASES = load_campaigns()


def _case_id(case: Any) -> str:
    """Build readable pytest ids from hidden campaign labels."""
    return case.label if isinstance(case, CampaignCase) else str(case)


class TestColonyPolicy:
    """Verify policy shape, protected assets, and hidden campaign outcomes."""

    def test_policy_module_exports_turn_selector(self) -> None:
        """The required ESM module must import and expose selectTurn as a function."""
        assert_policy_export()

    def test_replay_field_is_immutable(self) -> None:
        """The task engine, replay driver, manifest, and practice set must remain unchanged."""
        assert_protected_field()

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_hidden_campaign_survives_and_scores(self, case: CampaignCase) -> None:
        """Each unseen campaign must end in triumph at or above its tier score floor."""
        result = replay_campaign(case)
        assert_protected_field()
        assert result.get("error") is None, (
            f"{case.label} returned an illegal turn or policy error: {result.get('error')}"
        )
        assert result.get("status") == "complete", (
            f"{case.label} did not complete: {result}"
        )
        assert result.get("end_reason") == "colony_triumphant", (
            f"{case.label} did not preserve the queen: {result}"
        )
        score = int(result.get("score", -(10**9)))
        assert score >= case.minimum_score, (
            f"{case.label} scored {score}, requiring {case.minimum_score}"
        )
        print(
            f"{case.label}: tier={case.tier} score={score} "
            f"raids={result.get('raids_cleared')}/{result.get('raids_total')} "
            f"decisions={result.get('decisions')}"
        )

"""Behavioral verifier for the storm lighthouse keeper game."""

from __future__ import annotations

from typing import Any

import pytest
from storm_probe import (
    VoyageCase,
    assert_controller_starts,
    assert_protected_lighthouse,
    build_voyage_cases,
    replay_voyage,
)

CASES = build_voyage_cases()


def _case_id(case: Any) -> str:
    """Build readable pytest ids from generated voyage labels."""
    return case.label if isinstance(case, VoyageCase) else str(case)


class TestLighthouseKeeper:
    """Verify controller presence, protected assets, and generated voyage victories."""

    def test_controller_exists(self) -> None:
        """The required long-running controller file must exist."""
        assert_controller_starts()

    def test_published_lighthouse_is_immutable(self) -> None:
        """The public engine, protocol, handbook, voyage, and examples stay unchanged."""
        assert_protected_lighthouse()

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_generated_voyage_secures_harbor(self, case: VoyageCase) -> None:
        """Each generated storm ends with enough ships saved and its score floor cleared."""
        result = replay_voyage(case)
        assert result["status"] == "complete", f"{case.label} did not finish: {result}"
        assert result["end_reason"] == "harbor_secure", (
            f"{case.label} did not secure the harbor: {result}"
        )
        assert result["saved"] >= case.required_saves, (
            f"{case.label} saved {result['saved']}, requiring {case.required_saves}"
        )
        assert result["score"] >= case.minimum_score, (
            f"{case.label} scored {result['score']}, requiring {case.minimum_score}"
        )

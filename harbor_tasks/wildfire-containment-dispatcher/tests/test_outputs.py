"""Behavioral verifier for the wildfire breakline game."""

from __future__ import annotations

from typing import Any

import pytest

from ember_probe import (
    IncidentCase,
    assert_controller_exists,
    assert_hidden_incidents,
    assert_protected_board,
    load_incidents,
    replay_incident,
)

CASES = load_incidents()


def _case_id(case: Any) -> str:
    """Build readable pytest ids from hidden incident labels."""
    return case.label if isinstance(case, IncidentCase) else str(case)


class TestWildfireBreakline:
    """Verify controller presence, protected board, and hidden fire_held victories."""

    def test_controller_exists(self) -> None:
        """The required online breakline controller must exist."""
        assert_controller_exists()

    def test_published_game_board_is_immutable(self) -> None:
        """The engine, handbook, schemas, and practice burn-days stay unchanged."""
        assert_protected_board()
        assert_hidden_incidents()

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_hidden_incident_holds_the_fire(self, case: IncidentCase) -> None:
        """Every hidden burn-day ends fire_held with enough structures and score."""
        result = replay_incident(case)
        assert result["status"] == "complete"
        assert result["end_reason"] == "fire_held", f"{case.label} failed: {result}"
        assert result["held"] >= case.required_holds
        assert result["score"] >= case.minimum_score
        print(
            f"{case.label}: score={result['score']} held={result['held']} "
            f"lost={result['lost']}"
        )

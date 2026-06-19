"""Milestone 2 verifier for Zoo Care."""

from __future__ import annotations

from typing import Any

import pytest

from common_zoo_care import (
    ZooCareMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_zoo_care_case,
)


def zoo_detail(tournament: dict[str, Any]) -> str:
    """Summarize milestone 2 zoo performance."""
    return (
        f"guests={tournament.get('guests_hosted')} "
        f"clean_congestion={tournament.get('clean_congestion_events')}"
    )


# Submitting this shipped sample plan unchanged is rejected so a static replay of
# /app/examples/minimal-plan.json cannot clear the milestone without optimization.
SAMPLE_PLAN_STRATEGY = {
    "habitat_priority": ["savanna", "jungle", "wetland", "arctic"],
    "keeper_assignments": {"keeper": "feed_first", "vet": "health_first", "guide": "guest_first"},
    "weights": {
        "health_penalty": 30,
        "cleanliness_penalty": 24,
        "guest_bonus": 20,
        "vip_guest_bonus": 30,
        "feed_bonus": 14,
    },
    "rotation_batch_size": 2,
}

MILESTONE = ZooCareMilestone(
    level=2,
    minimum_score=7200,
    seed_file="scored_seeds_m2.json",
    report_name="zoo_care_m2",
    ledger_detail=zoo_detail,
    forbidden_strategy=SAMPLE_PLAN_STRATEGY,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone2:
    """Milestone 2 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_afternoon_crowds_report(self) -> None:
        """Print milestone 2 configuration and score ledger."""
        print(f"\n{MILESTONE.report_name} cases={len(CASES)} min_score={MILESTONE.minimum_score}")
        yield
        print(f"\n{MILESTONE.report_name}_ledger")
        print(ledger_text(ROWS))

    def test_m2_solver_bundle_present(self) -> None:
        """Verify the simulator, package manifest, and solver entrypoint are present."""
        info = assert_solver_bundle(MILESTONE.level)
        ROWS.append(result_row("bundle", "-", "ok", "-", "-", f"solver={info['solver']}"))

    def test_m2_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
    def test_m2_afternoon_crowds_score(self, case: dict[str, int | str]) -> None:
        """Verify the afternoon crowds clear the score bar with an optimized strategy that is not the unmodified sample plan."""
        verify_zoo_care_case(MILESTONE, case, ROWS)

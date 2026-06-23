"""Milestone 3 verifier for Hospital Triage."""

from __future__ import annotations

from typing import Any

import pytest

from common_hospital_triage import (
    HospitalTriageMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_hospital_triage_case,
)


def triage_detail(tournament: dict[str, Any]) -> str:
    """Summarize milestone 3 emergency-department performance."""
    return (
        f"seen={tournament.get('patients_seen')} "
        f"deterioration={tournament.get('deterioration_events')}"
    )


# Submitting this shipped sample plan unchanged is rejected so a static replay of
# /app/examples/minimal-plan.json cannot clear the milestone without optimization.
SAMPLE_PLAN_STRATEGY = {
    "department_priority": ["resus", "majors", "minors", "peds"],
    "clinician_assignments": {"physician": "treat_first", "specialist": "stabilize_first", "nurse": "critical_first"},
    "weights": {
        "deterioration_penalty": 30,
        "imaging_backlog_penalty": 24,
        "ambulance_bonus": 20,
        "critical_bonus": 30,
        "treatment_bonus": 14,
    },
    "rotation_batch_size": 2,
}

MILESTONE = HospitalTriageMilestone(
    level=3,
    minimum_score=12800,
    seed_file="scored_seeds_m3.json",
    report_name="hospital_triage_m3",
    ledger_detail=triage_detail,
    forbidden_strategy=SAMPLE_PLAN_STRATEGY,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone3:
    """Milestone 3 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_mass_casualty_report(self) -> None:
        """Print milestone 3 configuration and score ledger."""
        print(f"\n{MILESTONE.report_name} cases={len(CASES)} min_score={MILESTONE.minimum_score}")
        yield
        print(f"\n{MILESTONE.report_name}_ledger")
        print(ledger_text(ROWS))

    def test_m3_solver_bundle_present(self) -> None:
        """Verify the simulator, package manifest, and solver entrypoint are present."""
        info = assert_solver_bundle(MILESTONE.level)
        ROWS.append(result_row("bundle", "-", "ok", "-", "-", f"solver={info['solver']}"))

    def test_m3_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
    def test_m3_mass_casualty_score(self, case: dict[str, int | str]) -> None:
        """Verify the mass casualty weekend clears the score bar with an optimized strategy that is not the unmodified sample plan."""
        verify_hospital_triage_case(MILESTONE, case, ROWS)

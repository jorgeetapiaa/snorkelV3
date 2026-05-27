"""Milestone 2 verifier for Power Grid Balancing."""

from __future__ import annotations

from typing import Any

import pytest

from common_power_grid_balancing import (
    PowerGridMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_power_grid_case,
)


def regional_grid_detail(tournament: dict[str, Any]) -> str:
    """Summarize milestone 2 tournament outcome."""
    return f"failed={tournament.get('failed', 0)} shed_mw={tournament.get('total_shed_mw', '-')}"


MILESTONE = PowerGridMilestone(
    level=2,
    minimum_score=1100000,
    seed_file="scored_seeds_m2.json",
    report_name="power_grid_m2",
    ledger_detail=regional_grid_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone2:
    """Milestone 2 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_regional_grid_report(self) -> None:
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
    def test_m2_regional_grid_score(self, case: dict[str, int | str]) -> None:
        """Verify the regional balancing tournament clears the milestone 2 score bar."""
        verify_power_grid_case(MILESTONE, case, ROWS)

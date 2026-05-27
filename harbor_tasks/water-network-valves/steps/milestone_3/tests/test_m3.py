"""Milestone 3 verifier for Water Network Valves."""

from __future__ import annotations

from typing import Any

import pytest

from common_water_network_valves import (
    WaterNetworkMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_water_network_case,
)


def highland_week_detail(tournament: dict[str, Any]) -> str:
    """Summarize milestone 3 tournament outcome."""
    return (
        f"failed={tournament.get('failed', 0)} "
        f"shortfall_gpm={tournament.get('total_shortfall_gpm', '-')} "
        f"pressure_failures={tournament.get('total_pressure_failures', '-')}"
    )


MILESTONE = WaterNetworkMilestone(
    level=3,
    minimum_score=19400,
    seed_file="scored_seeds_m3.json",
    report_name="water_network_m3",
    ledger_detail=highland_week_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone3:
    """Milestone 3 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_highland_week_report(self) -> None:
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
    def test_m3_highland_week_score(self, case: dict[str, int | str]) -> None:
        """Verify the highland week tournament clears the milestone 3 score bar."""
        verify_water_network_case(MILESTONE, case, ROWS)

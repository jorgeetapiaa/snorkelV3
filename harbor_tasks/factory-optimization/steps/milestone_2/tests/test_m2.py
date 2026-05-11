"""Milestone 2 verifier for Factory Optimization."""

from __future__ import annotations

from typing import Any

import pytest

from common_factory_optimization import (
    FactoryOptimizationMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_factory_optimization_case,
)


def medium_factory_detail(economics: dict[str, Any]) -> str:
    """Summarize milestone 2 factory economics."""
    return (
        f"revenue={economics.get('revenue_per_hour', 0)} "
        f"resource_cost={economics.get('resource_cost_per_hour', 0)} "
        f"machine_cost={economics.get('machine_cost_per_hour', 0)}"
    )


MILESTONE = FactoryOptimizationMilestone(
    level=2,
    minimum_score=17000,
    seed_file="scored_seeds_m2.json",
    report_name="factory_optimization_m2",
    ledger_detail=medium_factory_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone2:
    """Milestone 2 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_medium_factory_report(self) -> None:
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
    def test_m2_medium_factory_score(self, case: dict[str, int | str]) -> None:
        """Verify the medium factory clears the milestone 2 net revenue bar."""
        verify_factory_optimization_case(MILESTONE, case, ROWS)

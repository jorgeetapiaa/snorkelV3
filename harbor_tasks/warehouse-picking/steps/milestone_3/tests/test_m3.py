"""Milestone 3 verifier for Warehouse Picking."""

from __future__ import annotations

from typing import Any

import pytest

from common_warehouse_picking import (
    WarehousePickingMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_warehouse_picking_case,
)


def warehouse_detail(ledger: dict[str, Any]) -> str:
    """Summarize milestone 3 warehouse picking performance."""
    return f"orders={ledger.get("orders_picked")} avg_travel={ledger.get("average_travel")}"


MILESTONE = WarehousePickingMilestone(
    level=3,
    minimum_score=20500,
    seed_file="scored_seeds_m3.json",
    report_name="warehouse_picking_m3",
    ledger_detail=warehouse_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone3:
    """Milestone 3 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_warehouse_report(self) -> None:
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
    def test_m3_warehouse_score(self, case: dict[str, int | str]) -> None:
        """Verify the dense fulfillment warehouse clears the milestone 3 score bar."""
        verify_warehouse_picking_case(MILESTONE, case, ROWS)

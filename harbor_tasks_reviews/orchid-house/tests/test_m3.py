"""Milestone 3 verifier for Orchid House."""

from __future__ import annotations

from typing import Any

import pytest

from common_orchid_house import (
    OrchidMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_orchid_case,
)


def large_house_detail(ledger: dict[str, Any]) -> str:
    """Summarize milestone 3 greenhouse economics."""
    return f"cash={ledger.get('cash')} sold={ledger.get('plants_sold')} purchase={ledger.get('purchase_spend')}"


MILESTONE = OrchidMilestone(
    level=3,
    minimum_score=460000,
    seed_file="scored_seeds_m3.json",
    report_name="orchid_house_m3",
    ledger_detail=large_house_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def publish_large_house_report() -> None:
    """Print milestone 3 configuration and score ledger."""
    print(f"\n{MILESTONE.report_name} cases={len(CASES)} min_score={MILESTONE.minimum_score}")
    yield
    print(f"\n{MILESTONE.report_name}_ledger")
    print(ledger_text(ROWS))


def test_m3_solver_bundle_present() -> None:
    """Verify the simulator, package manifest, and solver entrypoint are present."""
    info = assert_solver_bundle(MILESTONE.level)
    ROWS.append(result_row("bundle", "-", "ok", "-", "-", f"solver={info['solver']}"))


def test_m3_source_hashes_intact() -> None:
    """Verify protected simulator files match the expected hash manifest."""
    info = assert_frozen_hashes()
    ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))


@pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
def test_m3_large_house_score(case: dict[str, int | str]) -> None:
    """Verify the large greenhouse clears the milestone 3 score bar."""
    verify_orchid_case(MILESTONE, case, ROWS)

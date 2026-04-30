"""Milestone 1 verifier for Cat Traversal."""

from __future__ import annotations

from typing import Any

import pytest

from common_cat_traversal import (
    CatTraversalMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_cat_traversal_case,
)


def small_city_detail(ledger: dict[str, Any]) -> str:
    """Summarize milestone 1 city economics."""
    return (
        f"floors={ledger.get('floors_destroyed', 0)} "
        f"powerplants={ledger.get('powerplants_used', 0)} "
        f"deaths={len(ledger.get('deaths', []) or [])}"
    )


MILESTONE = CatTraversalMilestone(
    level=1,
    minimum_score=15000,
    seed_file="scored_seeds_m1.json",
    report_name="cat_traversal_m1",
    ledger_detail=small_city_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def publish_small_city_report() -> None:
    """Print milestone 1 configuration and score ledger."""
    print(f"\n{MILESTONE.report_name} cases={len(CASES)} min_score={MILESTONE.minimum_score}")
    yield
    print(f"\n{MILESTONE.report_name}_ledger")
    print(ledger_text(ROWS))


def test_m1_solver_bundle_present() -> None:
    """Verify the simulator, package manifest, and solver entrypoint are present."""
    info = assert_solver_bundle(MILESTONE.level)
    ROWS.append(result_row("bundle", "-", "ok", "-", "-", f"solver={info['solver']}"))


def test_m1_source_hashes_intact() -> None:
    """Verify protected simulator files match the expected hash manifest."""
    info = assert_frozen_hashes()
    ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))


@pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
def test_m1_small_city_score(case: dict[str, int | str]) -> None:
    """Verify the small city clears the milestone 1 score bar."""
    verify_cat_traversal_case(MILESTONE, case, ROWS)

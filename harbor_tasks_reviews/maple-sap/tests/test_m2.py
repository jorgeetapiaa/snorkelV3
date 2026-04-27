"""Milestone 2 verifier for Maple Sap."""

from __future__ import annotations

from typing import Any

import pytest

from common_maple_sap import (
    MapleMilestone,
    assert_frozen_hashes,
    assert_solver_ready,
    make_row,
    maple_report,
    verify_maple_case,
)


def medium_forest_note(state: dict[str, Any]) -> str:
    """Summarize medium forest score details."""
    summary = state.get("score_summary", {})
    return f"samples={summary.get('samples')} sold={summary.get('soldUnits')}"


MILESTONE = MapleMilestone(
    level=2,
    score_floor=90000,
    seed_file="scored_seeds_m2.json",
    report_label="maple_sap_m2",
    note_from_state=medium_forest_note,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def print_medium_ledger() -> None:
    """Print a compact milestone 2 ledger."""
    print(f"\n{MILESTONE.report_label} cases={len(CASES)} min_score={MILESTONE.score_floor}")
    yield
    print(f"\n{MILESTONE.report_label}_ledger")
    print(maple_report(ROWS))


def test_m2_static_files_match_hashes() -> None:
    """Verify protected source hashes match the manifest."""
    info = assert_frozen_hashes()
    ROWS.append(make_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))


def test_m2_solver_exists() -> None:
    """Verify the level 2 solver exists in /app."""
    info = assert_solver_ready(MILESTONE.level)
    ROWS.append(make_row("smoke", "-", "ok", "-", "-", f"{info['solver']} present"))


@pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
def test_m2_medium_forest_score(case: dict[str, int | str]) -> None:
    """Verify the medium forest finishes above the score bar."""
    verify_maple_case(MILESTONE, case, ROWS)

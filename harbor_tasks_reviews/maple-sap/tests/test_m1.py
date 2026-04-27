"""Milestone 1 verifier for Maple Sap."""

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


def starter_note(state: dict[str, Any]) -> str:
    """Summarize starter forest score details."""
    summary = state.get("score_summary", {})
    return f"workers={len(state.get('workers', []))} sold={summary.get('soldUnits')}"


MILESTONE = MapleMilestone(
    level=1,
    score_floor=22000,
    seed_file="scored_seeds_m1.json",
    report_label="maple_sap_m1",
    note_from_state=starter_note,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def print_starter_ledger() -> None:
    """Print a compact milestone 1 ledger."""
    print(f"\n{MILESTONE.report_label} cases={len(CASES)} min_score={MILESTONE.score_floor}")
    yield
    print(f"\n{MILESTONE.report_label}_ledger")
    print(maple_report(ROWS))


def test_m1_js_bundle_ready() -> None:
    """Verify the JS simulator, package manifest, and solver entrypoint are present."""
    assert_solver_ready(MILESTONE.level, include_source_smoke=True)
    ROWS.append(make_row("bundle", "-", "ok", "-", "-", "js files and solver present"))


def test_m1_solver_exists() -> None:
    """Verify the level 1 solver exists in /app."""
    info = assert_solver_ready(MILESTONE.level)
    ROWS.append(make_row("smoke", "-", "ok", "-", "-", f"{info['solver']} present"))


def test_m1_static_files_match_hashes() -> None:
    """Verify protected JS source and package manifest are unchanged."""
    info = assert_frozen_hashes()
    ROWS.append(make_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))


@pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
def test_m1_starter_forest_score(case: dict[str, int | str]) -> None:
    """Verify the starter forest finishes above the score bar."""
    verify_maple_case(MILESTONE, case, ROWS)

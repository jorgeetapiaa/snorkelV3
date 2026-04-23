"""Milestone 1 verifier for Maple Sap."""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from common_maple_sap import (
    EXPECTED_END_REASON,
    EXPECTED_STATUS,
    PACKAGE_PATH,
    SRC_ROOT,
    assert_frozen_hashes,
    case_sheet,
    label_cases,
    load_seed_file,
    managed_server,
    run_case_to_state,
    solver_filename,
    solver_path,
)

LEVEL = 1
MIN_SCORE = 22000
CASES = label_cases(load_seed_file("scored_seeds_m1.json"))
ROWS: List[Dict[str, Any]] = []


def _row(phase: str, case: str, result: str, score: Any, turn: Any, note: str) -> None:
    """Append one row to the milestone 1 report ledger."""
    ROWS.append(
        {
            "phase": phase,
            "case": case,
            "result": result,
            "score": score,
            "turn": turn,
            "note": note,
        }
    )


@pytest.fixture(scope="module", autouse=True)
def ledger() -> None:
    """Print a compact milestone 1 ledger."""
    print(f"\nmaple_sap_m1 cases={len(CASES)} min_score={MIN_SCORE}")
    yield
    print("\nmaple_sap_m1_ledger")
    print(case_sheet(ROWS))


def test_m1_js_bundle_ready() -> None:
    """Verify the JS simulator, package manifest, and solver entrypoint are present."""
    assert SRC_ROOT.exists(), "src must exist in /app"
    assert PACKAGE_PATH.exists(), "package.json must exist in /app"
    assert solver_path(LEVEL).exists(), f"{solver_filename(LEVEL)} must exist in /app"
    _row("bundle", "-", "ok", "-", "-", "js files and solver present")


def test_m1_static_files_match_hashes() -> None:
    """Verify protected JS source and package manifest are unchanged."""
    info = assert_frozen_hashes()
    _row("hash", "-", "ok", "-", "-", f"files={info['file_count']}")


@pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
def test_m1_case(case: Dict[str, int | str]) -> None:
    """Verify the starter forest finishes above the score bar."""
    label = str(case["label"])
    with managed_server(level=LEVEL) as server:
        state = run_case_to_state(server, case)

    score = int(state.get("score", -(10**9)))
    turn = int(state.get("turn", -1))

    assert_frozen_hashes()
    assert state.get("status") == EXPECTED_STATUS, f"expected status {EXPECTED_STATUS!r} for {label}, got {state.get('status')!r}"
    assert state.get("end_reason") == EXPECTED_END_REASON, (
        f"expected end_reason {EXPECTED_END_REASON!r} for {label}, got {state.get('end_reason')!r}"
    )
    assert score >= MIN_SCORE, f"score below milestone 1 bar for {label}: got {score}, need {MIN_SCORE}"

    summary = state.get("score_summary", {})
    note = f"workers={len(state.get('workers', []))} sold={summary.get('soldUnits')}"
    _row("case", label, str(state.get("status")), score, turn, note)
    print(f"maple_sap_m1 {label} passed score={score} turn={turn}")

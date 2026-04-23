"""Milestone 2 verifier for Maple Sap."""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from common_maple_sap import (
    EXPECTED_END_REASON,
    EXPECTED_STATUS,
    assert_frozen_hashes,
    case_sheet,
    label_cases,
    load_seed_file,
    managed_server,
    run_case_to_state,
)

LEVEL = 2
MIN_SCORE = 90000
CASES = label_cases(load_seed_file("scored_seeds_m2.json"))
ROWS: List[Dict[str, Any]] = []


def _row(phase: str, case: str, result: str, score: Any, turn: Any, note: str) -> None:
    """Append one row to the milestone 2 report ledger."""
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
    """Print a compact milestone 2 ledger."""
    print(f"\nmaple_sap_m2 cases={len(CASES)} min_score={MIN_SCORE}")
    yield
    print("\nmaple_sap_m2_ledger")
    print(case_sheet(ROWS))


def test_m2_static_files_match_hashes() -> None:
    """Verify protected source hashes match the manifest."""
    info = assert_frozen_hashes()
    _row("hash", "-", "ok", "-", "-", f"files={info['file_count']}")


@pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
def test_m2_case(case: Dict[str, int | str]) -> None:
    """Verify the medium forest finishes above the score bar."""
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
    assert score >= MIN_SCORE, f"score below milestone 2 bar for {label}: got {score}, need {MIN_SCORE}"

    summary = state.get("score_summary", {})
    note = f"samples={summary.get('samples')} sold={summary.get('soldUnits')}"
    _row("case", label, str(state.get("status")), score, turn, note)
    print(f"maple_sap_m2 {label} passed score={score} turn={turn}")

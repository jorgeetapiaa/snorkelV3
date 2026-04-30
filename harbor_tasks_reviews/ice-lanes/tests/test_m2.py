"""Milestone 2 verifier for Ice Lanes."""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from common_ice_lanes import (
    END_REASON_EXPECTED,
    STATUS_EXPECTED,
    assert_frozen_hashes,
    load_seed_file,
    managed_server,
    render_table,
    run_solver_and_fetch_state,
)

M2_MIN_SCORE = 20
M2_SEEDS = "scored_seeds_m2.json"
REPORT_ROWS: List[Dict[str, Any]] = []


@pytest.fixture(scope="module", autouse=True)
def verbose_report() -> None:
    """Print milestone configuration and summary rows."""
    seeds = load_seed_file(M2_SEEDS)
    print(f"\nice_lanes_m2_config cases={len(seeds)} level=2 min_score={M2_MIN_SCORE}")
    yield
    print("\nice_lanes_m2_summary")
    print(render_table(REPORT_ROWS))


def test_m2_hashes() -> None:
    """Verify frozen source hashes still match the manifest."""
    hashes = assert_frozen_hashes()
    REPORT_ROWS.append(
        {
            "kind": "hash",
            "case": "-",
            "status": "ok",
            "score": "-",
            "turn": "-",
            "detail": f"files={hashes['files_checked']}",
        }
    )


@pytest.mark.parametrize(
    "case_seed",
    list(enumerate(load_seed_file(M2_SEEDS), start=1)),
    ids=lambda item: f"case{item[0]}",
)
def test_m2_seed(case_seed: tuple[int, int]) -> None:
    """Verify the seeded milestone run completes above the medium-lake threshold."""
    case_id, seed = case_seed
    with managed_server(level=2) as server:
        state = run_solver_and_fetch_state(server, seed)

    score = int(state.get("score", -(10**9)))
    turn = int(state.get("turn", -1))
    assert_frozen_hashes()
    assert state.get("status") == STATUS_EXPECTED, (
        f"Expected status {STATUS_EXPECTED!r}, got {state.get('status')!r}"
    )
    assert state.get("end_reason") == END_REASON_EXPECTED, (
        f"Expected end_reason {END_REASON_EXPECTED!r}, got {state.get('end_reason')!r}"
    )
    assert score >= M2_MIN_SCORE, (
        f"Milestone 2 score below threshold for case {case_id}: got {score}, need {M2_MIN_SCORE}"
    )
    ledger = state.get("ledger", {})
    REPORT_ROWS.append(
        {
            "kind": "case",
            "case": f"case{case_id}",
            "status": state.get("status"),
            "score": score,
            "turn": turn,
            "detail": f"mined={ledger.get('mined')} delivered={ledger.get('delivered')}",
        }
    )
    print(f"M2 case complete: score={score} turn={turn}")
